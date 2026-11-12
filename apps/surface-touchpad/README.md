# Surface Touchpad — 0.1.0

App nativa GNOME, GTK 4 e libadwaita, per il touchpad Surface Laptop 7
`045E:0C77` già gestito da IPTSD. Prima versione da verificare sul dispositivo.
L'interfaccia è in italiano. Il pacchetto Python `all` è installabile su ARM64.

## Installazione su Ubuntu

Estrai questo archivio, apri un terminale nella cartella `surface-touchpad`:

```bash
sudo apt install ./dist/surface-touchpad_0.1.0_all.deb
surface-touchpad
```

L'app compare anche nel menu GNOME come **Surface Touchpad**.
Non avviare tutta l'interfaccia con sudo. L'app chiede l'autenticazione
tramite Polkit solo per le operazioni hardware.

Richiede IPTSD già funzionante e `/usr/bin/iptsd-calibrate` compatibile con
il touchpad. Non installa driver o firmware e non sostituisce la configurazione
di avvio del Surface. Lo strumento IPTSD personalizzato resta un componente
esterno, non incluso nel pacchetto.

## Cosa fa

- **Dispositivo**: rileva il touchpad tramite l'ID HID, indipendentemente dal numero hidraw.
- **Puntatore**: velocità, scorrimento, tocco, trascinamento e disattivazione durante
  la digitazione tramite le impostazioni GNOME del proprio utente. Le chiavi
  non disponibili vengono omesse. Annulla ripristina i valori all'apertura dell'app.
- **Prova**: traccia del puntatore, conteggio clic e scorrimento orizzontale/verticale.
  Mostra eventi GNOME, non una heatmap né il numero reale di dita.
- **Calibrazione**: esegue il calibratore reale IPTSD per 30 secondi. Interrompe
  temporaneamente solo l'istanza di servizio corrispondente al touchpad; la
  riattiva in un blocco di ripristino anche se il calibratore fallisce.
- Non usa crocette da touchscreen e non calibra la forza del clic aptico.
- Non modifica kernel, Device Tree, firmware o servizio di gestione energia.

## Misurazione guidata

1. Inizia con **Puntatore** e **Prova**: per velocità e scorrimento spesso basta
   regolare GNOME, senza calibrare il sensore.
2. Per la calibrazione prepara una tastiera o un mouse esterno: il touchpad
   smetterà temporaneamente di controllare il puntatore. La misura finisce da sola.
3. Scegli **Misura per 30 secondi**, conferma e autentica. Durante la misura muovi
   un dito su tutta la superficie e varia leggermente l'inclinazione; prova le
   dita una alla volta. Evita il palmo. Il contatore deve aumentare.
4. Il servizio riparte e l'app mostra le misure. Sono richiesti almeno 100
   campioni, ID esatto e quattro parametri finiti e coerenti. Il formato
   riconosciuto è quello del fork alex-lentz, che genera file
   `iptsd_calib_045E_0C77_*_2mm.conf`, e di versioni con lo stesso formato.
5. **Applica** è una seconda azione esplicita. Viene usata la variante `2mm`
   raccomandata dallo strumento, senza inventare misure. Prova poi il touchpad.
6. Se peggiora, scegli **Ripristina la calibrazione precedente**. Questo annulla
   l'ultimo salvataggio di questa app; non cancella gli altri file IPTSD.

La prima misura può fallire su un binario `iptsd-calibrate` con istruzioni ARM
non supportate o formato differente: l'app segnala l'errore senza applicare
configurazioni. `--help` funzionante non garantisce che il percorso di misura
del binario sia compatibile. Non è stata provata su un Surface reale durante
lo sviluppo; il primo collaudo fisico va eseguito con una tastiera disponibile.

## File e ripristino

La calibrazione salvata è limitata a `[Device] Vendor=0x045E, Product=0x0C77` in:

```
/etc/iptsd.d/99-surface-touchpad-045e-0c77.conf
```

L'app non modifica `/etc/iptsd.conf` o altri frammenti. Eventuali frammenti
caricati dopo questo file possono prevalere. I risultati delle misure restano
in `/var/lib/surface-touchpad/sessions`, accessibili a root. Il backup di un
salvataggio è in `/var/lib/surface-touchpad/previous.json`. Ripristino è a un
livello; un successivo salvataggio sostituisce il backup dell'app.

Se una nuova configurazione impedisce al servizio di ripartire, viene
ripristinato automaticamente il contenuto precedente del file dell'app.
Se il sistema si spegne o va in sospensione durante la misura, il servizio
può richiedere un riavvio manuale. Non sospendere durante la calibrazione.
Non viene mai riavviato ADSP.

In caso di touchpad fermo dopo una misura interrotta, con la tastiera:

```bash
sudo systemctl restart 'iptsd@dev-hidrawN.service'
```

Sostituisci `N` con il dispositivo mostrato nella scheda Dispositivo. Se non
puoi identificarlo, un riavvio normale riattiva il servizio tramite udev.

Rimozione dell'app (mantiene risultati e configurazione IPTSD):

```bash
sudo apt remove surface-touchpad
```

Prima della rimozione puoi usare il pulsante di ripristino se vuoi annullare
anche l'ultima calibrazione applicata.

## Sorgenti, build e verifiche

```bash
python3 -m unittest discover -s tests -v
bash build-deb.sh
```

Il backend privilegiato accetta solo `calibrate`, `apply SESSIONE` e `restore`.
Non accetta percorsi arbitrari, numeri di dispositivo o comandi da eseguire.
`status` non richiede privilegi. Il processo GUI rimane non privilegiato.

Il rilevamento e i file di calibrazione sono basati sui sorgenti pubblici:
https://github.com/alex-lentz/iptsd
(revisione consultata `3663e96e758145801c3cb1ce7c72f362d0d4a5f5`,
`src/apps/calibrate/calibrate.hpp` e `src/core/linux/config-loader.hpp`).
Il calibratore IPTSD resta sotto la propria licenza; non è distribuito qui.

Software fornito senza garanzie, sotto licenza MIT. Verificare sul proprio
dispositivo prima di integrarlo nella ISO o distribuirlo come soluzione collaudata.
