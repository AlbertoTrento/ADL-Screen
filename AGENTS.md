

<!-- ADL-SITE-WORKFLOW:INIZIO -->
## Schermate e pubblicazione dopo la preparazione iniziale

GitCode prepara il progetto una sola volta. Per le pubblicazioni successive usare i file di questo repository, senza riaprire GitCode.

- Quando viene richiesta la pubblicazione, compilare la versione corrente e prima di commit, tag e release eseguire `python tools/site_capture.py capture`. Per compilazione e cattura in sequenza usare `tools/site_release.ps1`, passando come array `BuildCommand` il comando di compilazione reale del progetto.
- La cattura usa esclusivamente il binario di release appena compilato dentro il progetto. Se necessario indicarlo con `--executable` o con l'array `launch` in `tools/site_capture.json`. Il giro interno esistente deve aprire le vere pagine e dichiarare `SHOT:1:nome`, le viste successive e `SHOT:DONE`; viene attivato soltanto nella sessione di cattura.
- Approvare le nuove immagini nell'anteprima. Una cattura fallita, incompleta o annullata conserva le immagini precedenti e ferma la pubblicazione. Non dichiarare aggiornate le immagini rimaste da una versione precedente.
- Pubblicare nel medesimo commit sorgenti, testi aggiornati di `sito.json`, copertina, schermate approvate e `images/screenshots-release.json`. Il sito li importa automaticamente da GitHub.
- Eseguire `python tools/site_capture.py check` prima della pubblicazione. Su un checkout nuovo collegare il controllo con `python tools/site_capture.py install-hook`; non sostituire hook personali esistenti.
- Per plugin, firmware, programmi senza un giro o senza una finestra propria occorre una procedura esterna specifica del loro host. Non usare foto simulate, vecchie o di altri programmi. Se manca quella procedura, segnalare il blocco e richiedere le informazioni o l'autorizzazione necessari; non modificare l'applicazione per aggiungerla senza autorizzazione.
- Queste regole non autorizzano da sole compilazioni, avvii, catture o pubblicazioni: eseguirle solo nell'ambito richiesto dall'utente.
<!-- ADL-SITE-WORKFLOW:FINE -->
