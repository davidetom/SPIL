- fare run senza gamma e senza k_scala
- fare run solo con utenze reali (no scenari diversi)

### Grafici

- fronte di pareto diviso per tipologia di rifiuto
- saturazione fisica e temporale dei camion
- km percorsi e camion attivati


### Domande

- k_scala: come calcolarlo (proposta: utilizzare valori minimi e massimi per costi e insoddisfazione per normalizzare le due componenti tra 0 e 1);
- gamma: uso corretto se usiamo il k_scala giusto;
- analisi solo su fabriano? o anche su grafi sintetici?
- aggiungere soluzione esatta (tramite gurobi o simili) per verificare la distanza tra le soluzioni trovate dalle euristiche e la soluzione ottima globale
- fronti di pareto: dopo una certa frequenza X le soluzioni trovate sono tutte dominate (costi e insoddisfazione crescono)