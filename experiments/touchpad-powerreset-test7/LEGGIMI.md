# Surface Touchpad PowerReset Test7 — prova sperimentale

Destinazione: Microsoft Surface Laptop 7 Romulus13, kernel 7.3.0-31-qcom-x1e aarch64.
Versione modulo: surface-pm-split-test7.

## Motivo della prova
Nel Device Tree attivo fornito, gli stati reset/active pilotano insieme GPIO65 e GPIO120; il regolatore vdd usa a sua volta GPIO65. Questa sovrapposizione è verificata nel file, ma non dimostra da sola la causa del blocco. Test6 ripristinava i feature report con esito positivo senza riattivare necessariamente il flusso di contatti.

La prova separa i segnali: solo il regolatore gestisce GPIO65, mentre il reset usa GPIO120. Il ritardo startup del regolatore passa da 100 ms a 1000 ms. Il modulo riparte dalla base Test4: disattiva IRQ, distrugge HID, rilascia il regolatore in sospensione; alla ripresa riaccende il sensore, rilascia reset, attende e richiede nuovamente descrittori e registrazione HID. Non conserva HID e non riproduce la cache Test6. La richiesta IRQ nasce disabilitata. Gli errori iniziali di pinctrl/regolatore vengono propagati; il driver non abilita runtime PM sul controller padre. La gestione runtime del controller resta affidata al relativo driver e al core SPI.

Non è un port completo del nuovo driver Chromium/upstream: conserva il trasporto esistente e i suoi limiti. La verifica dei descrittori avviene nel worker dopo complete: un eventuale insuccesso asincrono può lasciare il touchpad inutilizzabile senza far fallire formalmente la ripresa del sistema. Non è una soluzione già validata su hardware.

## Compilazione iniziale
Estrarre in ~/Sviluppo-Surface e avviare compila.sh con bash, senza sudo. Lo script controlla architettura/kernel, richiede gli header del kernel e compila in una cartella separata. Non installa né carica moduli. Al termine mostra il comando per preparare una voce GRUB opzionale.

## Preparazione opzionale dell’avvio
prepara-avvio.sh richiede sudo e il percorso del modulo compilato. Richiede fdtput (pacchetto device-tree-compiler), cpio, python3, modinfo e gli strumenti GRUB. Legge la voce /etc/grub.d/58_surface_touchpad_replay_test6 e il suo DTB originale in /boot. Se la struttura non corrisponde a quella analizzata, interrompe senza installare la prova.

Crea /etc/grub.d/59_surface_touchpad_split_test7, /boot/surface-touchpad-split-test7.dtb e /boot/surface-touchpad-split-test7.cpio. Il nuovo DTB è una copia del DTB di avvio, non una ricompilazione del dump attivo: lo script verifica che cambino soltanto due proprietà pins e startup-delay-us. Non include dati /chosen del dump fornito. Mantiene kernel, altre periferiche e catena initrd; aggiunge il modulo all’ultimo posto. Test6 resta predefinito. Il modulo Test7 rifiuta il vecchio DT con reset su entrambi i GPIO: non caricarlo manualmente nella sessione Test6.

Voce da selezionare manualmente: Ubuntu Surface - touchpad alimentazione e reset Test7.

## Verifica sul Surface
Controllare /sys/module/spi_hid/version e /sys/bus/spi/devices/spi0.0/transport_state. Provare prima accesso e movimenti, poi sospensione breve e infine una più lunga. Cercare nel journal kernel Surface PM Test7, soprattutto descriptor exchange and HID re-probe result=0. L’esito dei comandi non basta: verificare movimento reale e incremento interrupt spi0.0. Conservare mouse Bluetooth disponibile. Questa prova non corregge tremolio grafico, USB o consumo PCIe.

## Ritorno a Test6
Riavviare scegliendo Test6 (rimane il default). Per nascondere la prova, rendere non eseguibile /etc/grub.d/59_surface_touchpad_split_test7 e lanciare sudo update-grub. Non eliminare kernel, DTB o initrd precedenti. Il preparatore salva il backup in /root/surface-touchpad-test7.XXXXXX e ripristina grub.cfg se la fase di installazione fallisce.

## Verifiche svolte prima della consegna
Sintassi bash dei due script; parsing Python; prova sul DTB ricavato dal DTS fornito: esattamente tre proprietà cambiate, nodi/riserve memoria/altre proprietà invariati; rifiuto destinazione esistente e modello diverso. Nessuna compilazione kernel ARM64 o verifica fisica eseguita qui. Compilazione e sospensione/ripresa sul Surface sono necessarie prima di considerare la prova riuscita.

## Provenienza e licenza
Sorgenti basati su Surface-Touchpad-Test4 (derivato dal driver Microsoft, SPDX GPL-2.0 e copyright originali mantenuti). modifiche-driver.patch documenta le differenze da Test4. Il progetto di riferimento è https://codeberg.org/PunkLab/surface-laptop7-ubuntu-stonking-arm64 (commit 0de6f1e7072bb9bde1ab772d8f668e4e9a86cf07); confronto con https://github.com/orvitpng/nix1e (commit b274dd722fb1797a369ffab34a05b28cf0401a94), devicetree/hardware/touch/touchpad.dtsi, che separa alimentazione GPIO65 e reset GPIO120. La discussione Romulus13 https://lists.openwall.net/linux-kernel/2026/11/05/3611 descrive perdita della modalità heatmap dopo reset e necessità di ricreare HID; non costituisce validazione di questa implementazione.
