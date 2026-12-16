# SolControl

Aplicació web pròpia per monitorar en temps real la producció solar i el consum elèctric de casa, desenvolupada per Joan Martinez Gallart.

Corre en Docker en un NAS QNAP i llegeix dos mesuradors KWS-303WF (Tuya) en local amb TinyTuya: un a la sortida de l'inversor (energia generada) i un altre del consum de la casa. A partir d'aquestes dues mesures calcula les cinc magnituds:

- **Generada** — producció dels panells
- **Consumida en casa** — consum total de l'habitatge
- **Autoconsumida** — part de la generació aprofitada a casa
- **Importada de red** — energia comprada a la xarxa
- **Exportada a red** — excedent abocat a la xarxa

## Funcions

- Panell en temps real amb les cinc magnituds (W i kWh acumulats), voltatge i temperatures interior/exterior
- Gràfiques diàries, setmanals, mensuals i anuals amb codi de colors compartit
- Estadístiques de temperatura (mitjana, màxima i mínima)
- Pàgina de dispositius SmartLife amb encesa/apagada
- API REST (`/api/live`) integrada amb Home Assistant: sensors de potència i energia, panell d'Energia i endolls de mesura individuals
- Historial en SQLite, mostreig cada 10 segons

## Tecnologia

Python · Flask · TinyTuya · SQLite · Chart.js · Docker

## Instal·lació

1. Copia `config_dispositivos.example.py` com a `config_dispositivos.py` i omple-hi les credencials dels teus dispositius Tuya. **Aquest fitxer no s'ha de pujar mai a GitHub** (ja és al `.gitignore`).
2. Arrenca amb Docker Compose:

```bash
docker compose up -d --build
```

3. Obre `http://localhost:3333`.

## Autor

Joan Martinez Gallart — Tortosa, Terres de l'Ebre.
Pàgina personal: https://joangallart-dot.github.io/
