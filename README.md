# mydealz2rss – GitHub Pages

Erstellt einen RSS-Feed aus der Mydealz-Startseite und veröffentlicht ihn über GitHub Pages. Keine eingehenden Verbindungen ins Heimnetz und keine zusätzlichen Python-Pakete.

## Betrieb

Der Workflow läuft alle zehn Minuten (jeweils Minute 03, 13, 23, 33, 43 und 53 UTC) und kann unter **Actions → RSS-Feed erzeugen und veröffentlichen → Run workflow** manuell gestartet werden. GitHub kann geplante Läufe verzögern oder auslassen. In öffentlichen Repositories können sie nach 60 Tagen ohne Repository-Aktivität deaktiviert werden.

Bei einem fehlgeschlagenen Abruf oder wenn keine Deals gefunden werden, schlägt der Workflow fehl; die zuletzt erfolgreich veröffentlichte Pages-Version bleibt erhalten. Wenn sich die Mydealz-Seite ändert oder GitHub-Runner blockiert werden, muss die Ursache geprüft werden. Der Feed ist öffentlich.

## GitHub-Einrichtung

1. Neues öffentliches Repository erstellen und Projektdateien inklusive `.github/workflows/feed.yml` auf den Standardbranch `main` hochladen.
2. Unter **Settings → Pages → Build and deployment → Source** die Option **GitHub Actions** wählen.
3. Unter **Actions** den Workflow manuell ausführen. Nach einem erfolgreichen Lauf ist die Datei unter der Pages-Projektadresse mit `/mydealz.xml` erreichbar. Der Actions-Tab zeigt die Ausgabe und mögliche Fehler.
4. Zunächst die Ausgabe und Aktualisierung prüfen; anschließend erst Home-Assistant-Add-on und den alten öffentlichen Zugriff abschalten.

## Eigene Domain

1. Die Domain in den GitHub-Profileinstellungen für Pages verifizieren. Danach im Repository unter **Settings → Pages → Custom domain** die gewünschte Subdomain eintragen. Das verhindert Subdomain-Takeover-Risiken; DNS erst danach umstellen.
2. In Cloudflare einen CNAME für die Subdomain auf `DEIN-GITHUB-USERNAME.github.io` setzen (ohne Repository-Namen). Zur Einrichtung und Diagnose zunächst „Nur DNS“ verwenden.
3. Wenn GitHub die Domain und das Zertifikat eingerichtet hat, unter Pages **Enforce HTTPS** aktivieren. DNS und Zertifikat können bis zu 24 Stunden benötigen. Die Feed-Adresse lautet `https://DEINE-SUBDOMAIN/mydealz.xml`.
4. Ohne Tailscale von außerhalb und nach dem nächsten geplanten Lauf prüfen. Falls FeedBurner als Quelle dient, dort ggf. die neue Feed-URL eintragen.

Die GitHub-Einrichtung und der Webseiten-Abruf von einem GitHub-Runner müssen nach dem Hochladen tatsächlich getestet werden; ein lokaler Test ersetzt dies nicht.

## Lokal testen

```sh
python3 -m unittest discover -s tests -v
python3 mydealz.py --output site/mydealz.xml
```

Das Programm benötigt Python 3.9 oder neuer und verwendet nur die Standardbibliothek. Die Logik basiert auf [dm82m/hassio-addons](https://github.com/dm82m/hassio-addons/tree/main/mydealz2rss), MIT-Lizenz siehe `LICENSE`. Das Projekt ist kein offizielles Angebot von Mydealz.
