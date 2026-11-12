#!/usr/bin/python3
"""Surface Touchpad: native GTK4/libadwaita front end, runs unprivileged."""
import collections
import json
import math
from pathlib import Path
import subprocess
import sys
import threading

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Adw, Gio, GLib, Gtk

APP_ID = 'org.punklab.SurfaceTouchpad'
HELPER = '/usr/lib/surface-touchpad/helper.py'
SCHEMA = 'org.gnome.desktop.peripherals.touchpad'

class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title='Surface Touchpad', default_width=780, default_height=760)
        self.busy = False
        self.session = None
        self.clicks = 0
        self.points = collections.deque(maxlen=100)
        self.device_ok = False
        self.settings = None
        self.saved = {}
        self.controls = []
        self.connect('close-request', self.on_close)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_content(box)
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title='Surface Touchpad', subtitle='Surface Laptop 7 · IPTSD'))
        box.append(header)
        switcher = Gtk.StackSwitcher(halign=Gtk.Align.CENTER, margin_top=8, margin_bottom=8)
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        switcher.set_stack(self.stack)
        box.append(switcher)
        box.append(self.stack)
        self.stack.set_vexpand(True)
        self.status_page()
        self.settings_page()
        self.calibration_page()
        self.test_page()
        self.operation(['status'], privileged=False)

    def page(self, name, title):
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        clamp = Adw.Clamp(maximum_size=700)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20,
                          margin_start=20, margin_end=20, margin_top=18, margin_bottom=24)
        clamp.set_child(content)
        scroll.set_child(clamp)
        self.stack.add_titled(scroll, name, title)
        return content

    def heading(self, parent, title, description):
        label = Gtk.Label(label=title, xalign=0, wrap=True)
        label.add_css_class('title-1')
        parent.append(label)
        label = Gtk.Label(label=description, xalign=0, wrap=True)
        label.add_css_class('dim-label')
        parent.append(label)

    def button(self, text, callback, suggested=False):
        button = Gtk.Button(label=text)
        if suggested:
            button.add_css_class('suggested-action')
        button.connect('clicked', callback)
        return button

    def status_page(self):
        page = self.page('status', 'Dispositivo')
        self.heading(page, 'Il tuo touchpad, sotto controllo',
            'Impostazioni del puntatore e calibrazione del sensore sono due operazioni distinte. '
            'La calibrazione hardware è limitata al touchpad Surface 045E:0C77.')
        group = Adw.PreferencesGroup(title='Stato del dispositivo')
        self.device_row = Adw.ActionRow(title='Touchpad Surface', subtitle='Ricerca in corso…')
        self.service_row = Adw.ActionRow(title='Servizio IPTSD', subtitle='Verifica in corso…')
        self.config_row = Adw.ActionRow(title='Calibrazione di questa app', subtitle='Non verificata')
        for row in (self.device_row, self.service_row, self.config_row):
            group.add(row)
        page.append(group)
        self.refresh = self.button('Aggiorna stato', lambda *_: self.operation(['status'], False))
        page.append(self.refresh)
        note = Gtk.Label(xalign=0, wrap=True, label='Le impostazioni GNOME si applicano al tuo utente. '
            'Solo misurazione e salvataggio IPTSD richiedono la password amministratore. '
            'L’app non modifica il touchscreen, il kernel o i firmware.')
        note.add_css_class('dim-label')
        page.append(note)
        self.message = Gtk.Label(label='Pronto.', xalign=0, wrap=True, selectable=True)
        page.append(self.message)

    def settings_page(self):
        page = self.page('settings', 'Puntatore')
        self.heading(page, 'Trova il comportamento giusto',
            'Le regolazioni vengono applicate subito. Puoi annullare le modifiche e tornare '
            'ai valori presenti all’apertura dell’app.')
        schema = Gio.SettingsSchemaSource.get_default().lookup(SCHEMA, True)
        if schema is None:
            page.append(Gtk.Label(label='Schema GNOME touchpad non disponibile.', wrap=True))
            return
        self.settings = Gio.Settings.new(SCHEMA)
        keys = set(schema.list_keys())
        group = Adw.PreferencesGroup(title='Movimento')
        page.append(group)
        for key, title, low, high, step in (
            ('speed', 'Velocità del puntatore', -1.0, 1.0, 0.05),
            ('scroll-speed', 'Velocità di scorrimento', 0.25, 3.0, 0.05),
        ):
            if key not in keys:
                continue
            self.remember(key)
            row = Adw.ActionRow(title=title)
            scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, high, step)
            scale.set_size_request(230, -1)
            scale.set_valign(Gtk.Align.CENTER)
            scale.set_draw_value(True)
            scale.set_digits(2)
            scale.set_value(self.settings.get_double(key))
            scale.set_sensitive(self.settings.is_writable(key))
            scale.connect('value-changed', self.scale_changed, key)
            self.settings.connect('changed::' + key, self.scale_refresh, key, scale)
            row.add_suffix(scale)
            group.add(row)
        group = Adw.PreferencesGroup(title='Tocco e gesti')
        page.append(group)
        for key, title, subtitle in (
            ('tap-to-click', 'Clic con un tocco', 'Tocca il touchpad senza premere.'),
            ('tap-and-drag', 'Trascinamento con doppio tocco', 'Tocca due volte e mantieni il dito appoggiato.'),
            ('tap-and-drag-lock', 'Blocco del trascinamento', 'Mantiene il trascinamento quando sollevi il dito.'),
            ('two-finger-scrolling-enabled', 'Scorrimento con due dita', 'Scorri in verticale e orizzontale.'),
            ('natural-scroll', 'Scorrimento naturale', 'Il contenuto segue la direzione delle dita.'),
            ('disable-while-typing', 'Disattiva mentre scrivi', 'Riduce i movimenti involontari durante la digitazione.'),
        ):
            if key not in keys:
                continue
            self.remember(key)
            row = Adw.ActionRow(title=title, subtitle=subtitle)
            switch = Gtk.Switch(valign=Gtk.Align.CENTER)
            self.settings.bind(key, switch, 'active', Gio.SettingsBindFlags.DEFAULT)
            row.add_suffix(switch)
            row.set_activatable_widget(switch)
            group.add(row)
        page.append(self.button('Annulla le modifiche al puntatore', self.restore_settings))

    def remember(self, key):
        self.saved[key] = self.settings.get_value(key)

    def scale_changed(self, scale, key):
        value = scale.get_value()
        if abs(self.settings.get_double(key) - value) > 0.001:
            if not self.settings.set_double(key, value):
                self.message.set_text('GNOME ha rifiutato il valore per ' + key)

    def scale_refresh(self, settings, changed, key, scale):
        value = settings.get_double(key)
        if abs(scale.get_value() - value) > 0.001:
            scale.set_value(value)

    def restore_settings(self, *_):
        for key, value in self.saved.items():
            self.settings.set_value(key, value)
        self.message.set_text('Ripristinate le impostazioni del puntatore presenti all’apertura.')

    def calibration_page(self):
        page = self.page('calibration', 'Calibrazione')
        self.heading(page, 'Misura i contatti del sensore',
            'IPTSD misura la dimensione e la forma dei contatti. Non è una calibrazione '
            'a crocette dello schermo e non regola la forza del clic aptico.')
        instructions = Adw.PreferencesGroup(title='Prima di iniziare')
        for title, subtitle in (
            ('1. Prepara la tastiera o un mouse esterno', 'Il puntatore del touchpad si fermerà per circa 30 secondi.'),
            ('2. Muovi un dito su tutta la superficie', 'Varia leggermente l’inclinazione; prova le dita una alla volta, senza appoggiare il palmo.'),
            ('3. Prova e scegli se applicare', 'IPTSD riparte automaticamente. I valori misurati vengono mostrati prima del salvataggio.'),
        ):
            instructions.add(Adw.ActionRow(title=title, subtitle=subtitle))
        page.append(instructions)
        self.calibrate_button = self.button('Misura per 30 secondi…', self.confirm_calibration, True)
        self.calibrate_button.set_sensitive(False)
        page.append(self.calibrate_button)
        self.progress = Gtk.ProgressBar(show_text=True, text='Nessuna misurazione in corso')
        page.append(self.progress)
        self.cal_message = Gtk.Label(label='La calibrazione attuale rimane invariata fino ad “Applica”.',
                                    xalign=0, wrap=True, selectable=True)
        page.append(self.cal_message)
        self.values_label = Gtk.Label(label='', xalign=0, selectable=True, wrap=True)
        self.values_label.add_css_class('monospace')
        page.append(self.values_label)
        self.apply_button = self.button('Applica i valori misurati', self.confirm_apply, True)
        self.apply_button.set_sensitive(False)
        page.append(self.apply_button)
        self.restore_button = self.button('Ripristina la calibrazione precedente…', self.confirm_restore)
        page.append(self.restore_button)
        self.controls = [self.calibrate_button, self.apply_button, self.restore_button, self.refresh]

    def dialog(self, title, body, label, callback):
        dialog = Adw.MessageDialog(transient_for=self, heading=title, body=body)
        dialog.add_response('cancel', 'Annulla')
        dialog.add_response('ok', label)
        dialog.set_response_appearance('ok', Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response('cancel')
        dialog.set_close_response('cancel')
        dialog.connect('response', lambda _, response: callback() if response == 'ok' else None)
        dialog.present()

    def confirm_calibration(self, *_):
        self.dialog('Iniziare la misurazione?',
            'Dopo l’autenticazione il touchpad non controllerà il puntatore per 30 secondi. '
            'Muovi un dito sulla superficie. Il servizio verrà riattivato prima di mostrare i risultati.',
            'Inizia', lambda: self.operation(['calibrate']))

    def confirm_apply(self, *_):
        if self.session:
            self.dialog('Applicare la calibrazione?',
                'Verranno salvati i valori misurati per il solo touchpad 045E:0C77. '
                'La configurazione precedente di questa app verrà conservata e IPTSD verrà riavviato.',
                'Applica', lambda: self.operation(['apply', self.session]))

    def confirm_restore(self, *_):
        self.dialog('Ripristinare la configurazione precedente?',
            'Annulla l’ultimo salvataggio eseguito da questa app. Gli altri file IPTSD rimangono invariati.',
            'Ripristina', lambda: self.operation(['restore']))

    def test_page(self):
        page = self.page('test', 'Prova')
        self.heading(page, 'Prova movimento, clic e scorrimento',
            'Questa area mostra eventi del puntatore GNOME, non i contatti grezzi del sensore. '
            'Sposta il cursore, fai clic e scorri con due dita.')
        self.area = Gtk.DrawingArea(content_width=600, content_height=290, hexpand=True)
        self.area.set_draw_func(self.draw)
        motion = Gtk.EventControllerMotion()
        motion.connect('motion', self.motion)
        self.area.add_controller(motion)
        click = Gtk.GestureClick()
        click.set_button(0)
        click.connect('pressed', self.clicked)
        self.area.add_controller(click)
        scroll = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.BOTH_AXES)
        scroll.connect('scroll', self.scrolled)
        self.area.add_controller(scroll)
        page.append(self.area)
        self.events = Gtk.Label(label='Clic: 0 · In attesa di eventi', xalign=0, wrap=True)
        page.append(self.events)
        page.append(self.button('Pulisci area di prova', self.clear_test))

    def draw(self, area, cr, w, h):
        cr.set_source_rgb(0.10, 0.14, 0.20)
        cr.paint()
        cr.set_source_rgba(1, 1, 1, 0.08)
        for x in range(0, w, 30):
            cr.move_to(x, 0)
            cr.line_to(x, h)
        for y in range(0, h, 30):
            cr.move_to(0, y)
            cr.line_to(w, y)
        cr.stroke()
        if self.points:
            cr.set_source_rgb(0.30, 0.78, 0.90)
            cr.set_line_width(2.5)
            for i, (x, y) in enumerate(self.points):
                if i == 0:
                    cr.move_to(x, y)
                else:
                    cr.line_to(x, y)
            cr.stroke()
            x, y = self.points[-1]
            cr.arc(x, y, 7, 0, 2 * math.pi)
            cr.fill()

    def motion(self, controller, x, y):
        self.points.append((x, y))
        self.area.queue_draw()

    def clicked(self, gesture, count, x, y):
        self.clicks += 1
        self.events.set_text(f'Clic: {self.clicks} · Pulsante {gesture.get_current_button()} · Sequenza {count}')

    def scrolled(self, controller, dx, dy):
        self.events.set_text(f'Clic: {self.clicks} · Scorrimento X {dx:.2f} / Y {dy:.2f}')
        return True

    def clear_test(self, *_):
        self.points.clear()
        self.clicks = 0
        self.area.queue_draw()
        self.events.set_text('Clic: 0 · In attesa di eventi')

    def operation(self, args, privileged=True):
        if self.busy:
            return
        self.busy = True
        if args[0] == 'calibrate':
            self.session = None
            self.values_label.set_text('')
            self.progress.set_fraction(0)
            self.progress.set_text('Attesa autenticazione…')
        for widget in self.controls:
            widget.set_sensitive(False)
        self.message.set_text('Operazione in corso…')
        thread = threading.Thread(target=self.worker, args=(args, privileged), daemon=True)
        thread.start()

    def worker(self, args, privileged):
        command = (['/usr/bin/pkexec', HELPER] if privileged else ['/usr/bin/python3', HELPER]) + args
        error = ''
        success = False
        try:
            with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, bufsize=1) as proc:
                for line in proc.stdout:
                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError:
                        error = (error + line)[-3000:]
                        continue
                    if event.get('type') in ('result', 'applied', 'restored', 'status'):
                        success = True
                    if event.get('type') == 'error':
                        error = event.get('message', 'Errore sconosciuto')
                    GLib.idle_add(self.event, event)
                code = proc.wait()
            if code != 0 and not error:
                error = f'Operazione non completata (codice {code}); autenticazione annullata o errore del servizio.'
            if not success and not error:
                error = 'Nessun risultato ricevuto.'
        except Exception as exc:
            error = str(exc)
        GLib.idle_add(self.finished, error.strip())

    def event(self, event):
        kind = event.get('type')
        if kind == 'status':
            dev = event.get('device')
            self.device_ok = bool(dev and event.get('active') and event.get('calibrator'))
            self.device_row.set_subtitle(f"{dev['id']} · {dev['path']}" if dev else event.get('message', 'Non rilevato'))
            self.service_row.set_subtitle('Attivo' if event.get('active') else 'Non attivo')
            self.config_row.set_subtitle('Presente' if event.get('configured') else 'Nessun file salvato da questa app')
            self.message.set_text('Dispositivo pronto.' if self.device_ok else 'Calibrazione non disponibile: controlla dispositivo, IPTSD e calibratore.')
        elif kind == 'preparing':
            self.cal_message.set_text(event['message'])
        elif kind == 'progress':
            fraction = event['elapsed'] / event['duration']
            self.progress.set_fraction(fraction)
            self.progress.set_text(f"{event['elapsed']:.0f} / {event['duration']} s · {event['samples']} campioni")
            self.cal_message.set_text('Muovi un dito sul touchpad. Il puntatore riprenderà al termine della misura.')
        elif kind == 'result':
            self.session = event['session']
            self.progress.set_fraction(1)
            self.progress.set_text(f"Misurazione completata · {event['samples']} campioni")
            self.values_label.set_text('\n'.join(f'{k}: {v:.3f}' for k, v in event['values'].items()))
            self.cal_message.set_text('IPTSD è ripartito. I valori misurati non sono ancora applicati. '
                '“Applica” usa la variante con margine raccomandata dal calibratore.')
            self.message.set_text('Misurazione completata; configurazione invariata.')
        elif kind in ('applied', 'restored'):
            self.cal_message.set_text(event['message'])
            self.message.set_text(event['message'])
            self.config_row.set_subtitle('Aggiorna stato per verificare')
        elif kind == 'error':
            self.message.set_text(event['message'])
            self.cal_message.set_text(event['message'])
        return GLib.SOURCE_REMOVE

    def finished(self, error):
        self.busy = False
        for widget in self.controls:
            widget.set_sensitive(True)
        self.calibrate_button.set_sensitive(self.device_ok)
        self.apply_button.set_sensitive(self.session is not None and self.device_ok)
        if error:
            self.message.set_text(error)
            self.cal_message.set_text(error)
            self.progress.set_text('Operazione non completata')
        return GLib.SOURCE_REMOVE

    def on_close(self, *_):
        if self.busy:
            self.message.set_text('Attendi la fine dell’operazione: il servizio touchpad deve essere ripristinato.')
            return True
        return False

class Application(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
    def do_activate(self):
        window = self.get_active_window()
        if window is None:
            window = Window(self)
        window.present()

if __name__ == '__main__':
    Application().run(sys.argv)
