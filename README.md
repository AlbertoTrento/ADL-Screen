# ADL_Screen

Il pannello touch per gestire stampe, CFS e bobina esterna sulla Creality K1C.

## A chi serve

ADL_Screen è destinato a chi usa una **Creality K1C con CFS, accesso root, Klipper e Moonraker** e vuole controllare la stampante dal display originale. Sostituisce l'interfaccia Creality e riunisce scelta del filamento, avvio dei file, temperature, movimento, regolazioni e manutenzione.

È utile quando si alternano CFS e bobina esterna, si cambia filamento durante una pausa o si interviene sulla macchina mentre si è davanti alla stampante. Il vantaggio pratico è avere sul touch operazioni che altrimenti richiedono l'interfaccia web o l'invio manuale di comandi e macro. Il pannello usa le funzioni di Klipper e le macro installate: non sostituisce lo slicer e non aggiunge da solo le funzioni mancanti nel firmware.

## Compatibilità e stato

La configurazione prevista è **Creality K1C con firmware CFS** (provata su `2.3.5.34`), accesso root e schermo originale. Non esistono versioni per altre stampanti, Android o Raspberry Pi.

Le versioni escono sul canale **nightly** nelle [Release ADL-Screen](https://github.com/AlbertoTrento/ADL-Screen/releases) e si installano dal pannello, in **Impostazioni > Aggiornamenti**.

## Funzioni principali

| Funzione | Utilità e limiti |
| --- | --- |
| CFS e bobina esterna | Consulta i quattro slot, materiale, colore e metri residui comunicati dal CFS. Modifica materiale e colore e registra quelli della bobina esterna. La scelta CFS/bobina esterna appare all'avvio quando il CFS risulta collegato. |
| Avvio della stampa | Scegli un G-code locale o su USB e avvialo dal display. Quando le relative macro sono disponibili puoi scegliere mesh disattivata, adattiva o completa e attivare lo spurgo adattivo. |
| Controllo del lavoro | Segui avanzamento, tempo rimanente, temperature e dati del file; dalla Home il tasto della velocità sceglie Lenta (50%), Normale (100%) o Veloce (125%); tocca l'anteprima per vederla a tutto schermo; metti in pausa, riprendi o interrompi. Avanzamento e tempo rimanente seguono la percentuale a tempo scritta dallo slicer. Escludi un singolo oggetto con tasti e testi grandi; servono oggetti etichettati nel G-code. |
| Gestione filamento | Carica la bobina esterna, ritira il filamento, estrudi o ritrai una quantità in millimetri e spegni l'ugello. Il cambio manuale dedicato compare durante la pausa. |
| Regolazioni e comandi macchina | Regola velocità, flusso, offset Z e Pressure Advance; gestisci movimento, home, motori, ventole e LED. La camera richiede le macro di controllo previste. |
| Calibrazioni | Accedi a mesh del piatto e profili, Input Shaper, analisi delle cinghie e PID. I comandi richiedono hardware, moduli e macro compatibili; i salvataggi con `SAVE_CONFIG` riavviano Klipper. |
| File e lavori precedenti | Ordina ed elimina file, consulta le ultime 100 stampe dello Storico con la loro anteprima e ristampa quelle ancora disponibili. Le anteprime stanno su fondo grigio, così si vedono anche i pezzi neri. I timelapse si guardano da Fluidd. |
| Console e macro | Invia G-code, consulta le risposte ed esegui macro, anche con parametri. Le macro disponibili dipendono dalla configurazione della stampante. |
| Impostazioni e strumenti opzionali | Scegli tra italiano, inglese, tedesco, francese e spagnolo; gestisci Wi-Fi e informazioni di sistema; imposta lo spegnimento dello schermo e bloccalo per pulirlo. Spoolman, strumenti TMC e dispositivi di alimentazione dipendono dai servizi rilevati. |

I codici materiale CFS con prefisso `1`, come `106003`, vengono ricondotti al catalogo quando esiste una corrispondenza: questo evita di mostrare soltanto un codice al posto del nome del materiale.

## Installazione

### Requisiti

- K1C con firmware CFS, root e display originale.
- SSH attivo, indirizzo IP della stampante e password di root.
- Klipper e Moonraker installati e funzionanti.
- Connessione di rete e accesso a Internet dalla stampante per il download e gli aggiornamenti.
- [ADL Script](https://github.com/AlbertoTrento/ADL-Script), con le macro necessarie alle operazioni descritte sotto.

Installare solo a macchina inattiva: nessuna stampa, riscaldamento, home o calibrazione in corso.

### Preparare ADL Script

Dal menu di ADL Script installare almeno:

```text
[Install] Menu > 6) Install Power Macros
[Install] Menu > 8) Install Klipper Adaptive Meshing & Purging
```

**Carica filamento** richiama `_CARICA_BOBINA_ESTERNA TEMP=...`, che si trova in `files/kamp/Start_Print.cfg` di ADL Script; le Power Macros in `files/power-config/gcode_macro.cfg` ripristinano il CFS a fine stampa. Senza queste integrazioni il pannello può aprirsi, ma le operazioni dipendenti dalle macro non sono complete.

### Effetti dell'installazione

L'installatore disattiva lo schermo Creality (`Monitor`, `display-server`), Creality Cloud, il collegamento LAN di Creality Print e gli aggiornamenti firmware OTA. Mostra un avviso e chiede conferma prima di procedere.

L'installatore è [`installer.sh`](installer.sh); il ripristino dello schermo Creality è [`reinstall-creality.sh`](reinstall-creality.sh).

### Metodo A: menu di ADL Script

Installare e aprire ADL Script seguendo la sua documentazione, quindi scegliere:

```text
[Customize & PowerScreen] Menu > 1) Install PowerScreen
```

Leggere l'avviso, confermare e selezionare `nightly`, il canale delle versioni pubblicate.

### Metodo B: installatore diretto

Collegarsi in SSH sostituendo il segnaposto con l'indirizzo della K1C:

```sh
ssh root@IP_DELLA_TUA_K1C
```

Scaricare ed eseguire l'installatore:

```sh
wget --no-check-certificate -O /tmp/powerscreen-installer.sh https://raw.githubusercontent.com/AlbertoTrento/ADL-Screen/main/installer.sh
sh /tmp/powerscreen-installer.sh nightly
```

L'installatore scarica `powerscreen-k1c.tar.gz` dalle [Release ADL-Screen](https://github.com/AlbertoTrento/ADL-Screen/releases), installa in `/usr/data/powerscreen`, conserva gli originali Creality in `/usr/data/powerscreen-backup`, configura servizio, moduli e macro, registra l'aggiornamento in Moonraker e riavvia Klipper e pannello.

I nomi interni `powerscreen`, `powerscreen-k1c.tar.gz` e `/usr/data/powerscreen` restano quelli usati dalle procedure esistenti.

## Uso

### Preparare e avviare un file

1. Preparare il G-code con lo slicer e renderlo disponibile a Moonraker, per esempio caricandolo da Fluidd, oppure usare una chiavetta USB riconosciuta dalla stampante.
2. Aprire la pagina dei file, scegliere **Local** o **USB**, aggiornare l'elenco e selezionare il file.
3. Premere **Stampa**. Se disponibili, scegliere mesh, spurgo adattivo e alimentazione **CFS** o **Bobina esterna**.
4. Per la bobina esterna, inserire prima il filamento fino all'estrusore. Il caricamento e lo spurgo automatici dipendono dalle macro ADL Script.
5. Confermare **Avvia** e seguire lo stato del lavoro.

#### Anteprima del pezzo più nitida

In **Stato stampa**, toccando l'anteprima del pezzo la si vede a tutto schermo; toccandola di nuovo si chiude. L'immagine è quella che lo slicer salva nel G-code: per averla nitida anche ingrandita, in OrcaSlicer aprire le impostazioni della **stampante** (icona di modifica accanto al nome della stampante), scheda **Base** (Basic information), e nel campo **G-code thumbnails** scrivere:

```
96x96/PNG,400x400/PNG
```

Salvare il profilo della stampante. Vale per i file preparati da quel momento in poi; i file già slicati mantengono l'anteprima che avevano.

#### Tempo rimanente

Percentuale e tempo rimanente seguono la percentuale a tempo che OrcaSlicer scrive nel G-code (comando `M73`, attivo di serie). All'inizio vale la stima dello slicer, poi il pannello la corregge con il ritmo reale della stampa. Per i file che non contengono `M73`, per esempio preparati con altri slicer, la stima si basa sulla parte di file già stampata ed è meno precisa sui pezzi con zone fitte e zone rade.

#### File di prova di Orca

A ogni invio OrcaSlicer carica prima un piccolo file di prova, `verify_job.gcode`, e poi il file vero. L'elenco dei file non lo mostra; resta visibile in Fluidd, da dove si può eliminare.

Il pannello imposta la sorgente tramite `BOX_ENABLE_CFS_PRINT ENABLE=0` per la bobina esterna o `ENABLE=1` per il CFS. Le opzioni di mesh e spurgo appaiono solo se vengono rilevati i rispettivi elementi di configurazione.

### Gestire CFS e filamento

Nella pagina CFS scegliere uno dei quattro slot, leggere i dettagli e usare **Modifica slot** per materiale e colore. **Controlla filamenti** richiede una rilettura al CFS. La casella **Bobina esterna** permette di salvare materiale e colore nelle impostazioni del pannello; non costituisce una misura automatica della bobina esterna.

Nella pagina Filamento impostare una temperatura adatta al materiale. **Carica filamento** usa la macro di caricamento e, quando necessario, propone prima l'home. **Togli filamento** riscalda, ritrae 100 mm e spegne l'ugello. **Carica mm** e **Scarica mm** usano lunghezza e velocità selezionate. **Spegni ugello** azzera il target dell'estrusore.

### Pausa e cambio manuale

Durante una pausa è disponibile il cambio manuale. Il progetto documenta il flusso con `M600`; la finestra manuale usa `PS_RESUME` e `PS_CANCEL`, mentre la schermata di stato richiama `PS_RESUME_PRINT` per riprendere.

**Dopo il caricamento manuale l'ugello può rimanere nella vaschetta di spurgo.** Il `RESUME` di fabbrica può rientrare diagonalmente e urtare la spazzola. Usare il tasto di ripresa del pannello o `PS_RESUME_PRINT`; non inviare un semplice `RESUME` da Fluidd o console mentre l'ugello è nella vaschetta. Il movimento effettivo dipende dalle macro installate.

### Regolazioni, calibrazioni e strumenti

Dalla pagina di regolazione intervenire su offset Z, velocità, flusso e Pressure Advance. I controlli di movimento consentono home, spostamenti per distanza e disattivazione dei motori. Usare ventole, LED e camera secondo i dispositivi e le macro disponibili.

Per la manutenzione aprire la funzione desiderata: **Bed Mesh** mostra la superficie e gestisce i profili; **Input Shaper** esegue misure sugli assi e permette di salvare i parametri; **Belts / Shake** offre analisi ed eccitazione delle cinghie; **PID Tune** calibra ugello o piatto alla temperatura scelta. Le operazioni con `SAVE_CONFIG` comportano il riavvio di Klipper. Pulizia ugello, TMC e alimentazione compaiono secondo le integrazioni rilevate.

La console invia comandi alla stampante e mostra le risposte; la pagina macro permette di selezionare una macro e compilare gli eventuali parametri.

### Schermo: spegnimento e pulizia

In **Impostazioni > Sistema** il campo **Spegnimento schermo** sceglie dopo quanto tempo senza tocchi lo schermo si spegne; la scelta vale subito, senza riavvio. Un tocco lo riaccende.

Il tasto **Pulisci schermo**, nella stessa pagina, rende lo schermo nero e insensibile ai tocchi per 30 secondi, così si può passare il panno senza premere nulla. Al termine si sblocca da solo.

### Storico e lingua

**Storico** mostra le stampe recenti con l'anteprima del pezzo e permette di ristampare un file ancora presente sulla stampante. I totali in alto sono calcolati dalle stampe dell'elenco. I video dei timelapse si guardano e si scaricano da Fluidd.

Da **Impostazioni > Lingua** scegliere italiano, inglese, tedesco, francese o spagnolo. L'italiano è il valore predefinito; la scelta viene salvata e il pannello viene riavviato per applicarla.

## Aggiornamento e rimozione

Si aggiorna dal pannello, in **Impostazioni > Aggiornamenti**. In alternativa, usare **Settings > Software Updates** in Fluidd, con la registrazione Moonraker prevista dall'installazione. Il pannello disabilita l'accesso all'aggiornamento quando rileva la macchina occupata in stampa.

Per rimuovere ADL_Screen, la procedura documentata è:

```text
[Customize & PowerScreen] Menu > 2) Remove PowerScreen
```

Oppure, da SSH:

```sh
sh /usr/data/powerscreen/reinstall-creality.sh
```

La procedura ripristina schermo e servizi Creality. Dopo la rimozione è consigliato riavviare la stampante.

## Schermate

### Home e stampa

| | |
| --- | --- |
| ![Home con il grafico delle temperature](images/screenshots/01-home-grafico.png)<br>Home con il grafico delle temperature | ![Home con la stampa in corso](images/screenshots/02-home-stampa.png)<br>Home con la stampa in corso |
| ![Impostazione della temperatura](images/screenshots/03-home-temperatura.png)<br>Impostazione della temperatura | ![Avvio della stampa: mesh, spurgo e filamento](images/screenshots/33-avvia-stampa.png)<br>Avvio della stampa: mesh, spurgo e filamento |
| ![Stato stampa](images/screenshots/04-stato-stampa.png)<br>Stato stampa | ![Stato stampa durante la stampa](images/screenshots/34-stato-stampa-in-stampa.png)<br>Stato stampa durante la stampa |

### Controlli

| | |
| --- | --- |
| ![Movimento](images/screenshots/05-movimento.png)<br>Movimento | ![Filamento](images/screenshots/06-filamento.png)<br>Filamento |
| ![Ventole accese](images/screenshots/07-ventole.png)<br>Ventole accese | ![Ventole spente](images/screenshots/08-ventole-spente.png)<br>Ventole spente |

### File

| | |
| --- | --- |
| ![File sulla stampante](images/screenshots/09-file-locale.png)<br>File sulla stampante | ![Storico delle stampe](images/screenshots/10-file-storico.png)<br>Storico delle stampe |

### CFS

| | |
| --- | --- |
| ![CFS: slot e bobina esterna](images/screenshots/11-cfs.png)<br>CFS: slot e bobina esterna | ![Modifica di uno slot](images/screenshots/12-cfs-modifica-slot.png)<br>Modifica di uno slot |
| ![Colore personalizzato](images/screenshots/13-cfs-colore-personalizzato.png)<br>Colore personalizzato |  |

### Calibrazioni

| | |
| --- | --- |
| ![Calibrazioni](images/screenshots/14-calibrazioni.png)<br>Calibrazioni | ![Mesh del piatto](images/screenshots/15-mesh-piatto.png)<br>Mesh del piatto |
| ![Regolazione fine](images/screenshots/16-regolazione-fine.png)<br>Regolazione fine | ![Input shaper](images/screenshots/17-input-shaper.png)<br>Input shaper |
| ![Cinghie](images/screenshots/18-cinghie.png)<br>Cinghie | ![Limiti](images/screenshots/19-limiti.png)<br>Limiti |
| ![Stato driver TMC](images/screenshots/20-tmc-spento.png)<br>Stato driver TMC | ![Stato driver TMC: un motore](images/screenshots/21-tmc-motore.png)<br>Stato driver TMC: un motore |
| ![Stato driver TMC: regolazioni avanzate](images/screenshots/22-tmc-regolazioni.png)<br>Stato driver TMC: regolazioni avanzate | ![Console](images/screenshots/23-console.png)<br>Console |
| ![Taratura PID](images/screenshots/24-taratura-pid.png)<br>Taratura PID | ![Pulizia ugello](images/screenshots/25-pulizia-ugello.png)<br>Pulizia ugello |

### Impostazioni

| | |
| --- | --- |
| ![Impostazioni](images/screenshots/26-impostazioni.png)<br>Impostazioni | ![Macro](images/screenshots/27-macro.png)<br>Macro |
| ![Wi-Fi](images/screenshots/28-wifi.png)<br>Wi-Fi | ![Sistema](images/screenshots/29-sistema.png)<br>Sistema |
| ![Lingua](images/screenshots/30-lingua.png)<br>Lingua | ![Aggiornamenti](images/screenshots/31-aggiornamenti.png)<br>Aggiornamenti |
| ![Riavvio](images/screenshots/32-riavvia.png)<br>Riavvio |  |

## Crediti e licenze

ADL_Screen è una versione modificata di [PowerScreen](https://github.com/borferkic/K1C-CFS-POWER-SCREEN) di Boris Fernández (Boris SdK), mantenuta da Alberto (AlbertoTrento) dal 6 novembre 2026. PowerScreen deriva da [GuppyScreen](https://github.com/ballaswag/guppyscreen) di ballaswag.

- **Codice:** GNU GPL-3.0, testo in [LICENSE](LICENSE).
- **PowerUI:** [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), con attribuzione a Boris Fernández, collegamento alla licenza e indicazione delle modifiche. L'uso commerciale richiede il permesso dell'autore. Vedere [LICENSE-POWERUI.md](LICENSE-POWERUI.md).
- PowerUI si basa su shadcn/ui; ulteriori attribuzioni, comprese Lucide, Z-Bolt e LVGL, sono conservate in [NOTICE.md](NOTICE.md).

