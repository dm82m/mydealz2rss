# mydealz2rss

mydealz2rss erstellt einen RSS-Feed aus den Deals und Gutscheinen auf der Startseite von [mydealz](https://www.mydealz.de/).

## Feed abonnieren

Der öffentliche Feed ist unter folgender Adresse erreichbar:

**https://mydealz2rss.sn15.de/**

Die Adresse kann direkt in einem RSS-Reader verwendet werden.

## Aktualisierung

Ein GitHub-Actions-Workflow ist dafür eingerichtet, den Feed alle zehn Minuten zu aktualisieren. Geplante Läufe können sich bei GitHub verzögern oder ausfallen; die automatische Ausführung wird derzeit noch geprüft. Der Workflow kann auch manuell über **Actions → RSS-Feed erzeugen und veröffentlichen → Run workflow** gestartet werden.

Schlägt der Abruf fehl oder werden keine Deals gefunden, bleibt der zuletzt erfolgreich veröffentlichte Feed erhalten. Ändert sich die Struktur der mydealz-Webseite, muss möglicherweise das Skript angepasst werden.

## Lokal ausführen

Python 3.9 oder neuer ist erforderlich. Das Skript verwendet ausschließlich die Python-Standardbibliothek.

```sh
python3 -m unittest discover -s tests -v
python3 mydealz.py --output site/mydealz.xml
```

## Lizenz

Die Logik basiert auf [dm82m/hassio-addons](https://github.com/dm82m/hassio-addons/tree/main/mydealz2rss). Dieses Projekt steht unter der [MIT-Lizenz](LICENSE) und ist kein offizielles Angebot von mydealz.
