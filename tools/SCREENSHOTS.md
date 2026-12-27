# Schermate dalla K1C

La procedura legge la versione realmente installata e si interrompe se non corrisponde ai sorgenti correnti. Non avvia stampe, non cambia temperature o movimenti e non modifica la configurazione della stampante.

Preparare il modulo SSH con `npm install --prefix target/site-capture-runtime --no-save ssh2@1.17.0`. La chiave del dispositivo deve essere già verificata in `~/.ssh/known_hosts`. La password viene richiesta localmente oppure letta da `ADL_CAPTURE_SSH_PASSWORD`; non salvarla nel repository. L’indirizzo è configurato in `tools/site_capture.json`.

Eseguire `python tools/site_capture.py capture`. Lasciare acceso il display sulla vista da acquisire: si legge il framebuffer fisico, si ruotano i pixel secondo il pannello e si confronta il binario con il pacchetto della release. Un display uniforme viene rifiutato.

Approvare la foto nell’anteprima, poi eseguire `python tools/site_capture.py check`. Pubblicare nello stesso commit `images/`, `sito.json`, README e strumenti di cattura.
