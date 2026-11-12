# Verifiche della versione 0.1.0

Verifiche automatiche eseguite durante la preparazione:

- 8 test backend superati: rilevamento HID del solo touchpad, rifiuto di
  parametri non validi e di misure di altri dispositivi, parser del file
  misurato, applicazione/ripristino, rollback dopo errore del servizio,
  ciclo di misura con processo calibratore simulato e riavvio IPTSD
  anche dopo errore del processo.
- Interfaccia avviata con GTK 4.14/libadwaita 1.5 su display virtuale:
  finestra, quattro schede, modifica/annullamento GSettings in memoria,
  avanzamento, risultati/errori simulati e dialogo di conferma.
- Scheda Calibrazione renderizzata e controllata visivamente.
- Sintassi Python e shell controllata; pacchetto Debian costruito con
  proprietà root e helper eseguibile; desktop file e policy XML verificati.

Non verificati in questo ambiente: lettura del sensore fisico Surface,
compatibilità delle istruzioni ARM del calibratore installato, riavvio del
vero servizio IPTSD, dialogo Polkit nella sessione GNOME dell'utente,
applicazione e qualità della calibrazione sul dispositivo reale.

Si tratta di una prima versione installabile, non di una calibrazione già
collaudata su hardware. Per il primo test usare una tastiera o un mouse esterno.
