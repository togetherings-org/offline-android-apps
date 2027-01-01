# Offline Android apps

Android apps from a local server, with no internet: a page where people tap an app to install it, and a mirror of the
[F-Droid](https://f-droid.org/) store with the same apps, so the F-Droid app can update them from the server too. It's for
[Internet-in-a-Box](https://internet-in-a-box.org/), [Faya Spot](https://github.com/togetherings-org/faya-spot), and other
servers on a local network, and works on plain HTTP.

[Download](https://github.com/togetherings-org/offline-android-apps/releases) · Plan: [#2](https://github.com/togetherings-org/offline-android-apps/issues/2)

It works by itself, or beside the other download pages of
[offline-downloads](https://github.com/togetherings-org/offline-downloads), which links to it.

**This isn't made or endorsed by F-Droid.** The apps and F-Droid's list are unchanged copies.

## What's in it

- **[F-Droid](https://f-droid.org/),** an app store with only free and open-source apps
- **[Kolibri](https://learningequality.org/kolibri/),** lessons to take home. It isn't on F-Droid, so it's
  [its makers' own file](https://github.com/learningequality/kolibri/releases), and F-Droid can't update it
- **[LocalSend](https://f-droid.org/packages/org.localsend.localsend_app),** to send files to a phone or computer nearby
- **[PaperKnife+](https://f-droid.org/packages/com.paperknifeplus.app/),** for everyday work with PDF files
- **[FairScan](https://f-droid.org/packages/org.fairscan.app/),** to scan paper pages into a PDF
- **[Nextcloud](https://f-droid.org/packages/com.nextcloud.client/)** and **[DAVx⁵](https://f-droid.org/packages/at.bitfire.davdroid/),**
  for people with a Nextcloud account: files and photos, and contacts and calendars

The page says which Android each one needs: 7 for the first ones, up to 9 for Nextcloud. The whole store is about 600 MB.

**There's no list or signing key of our own.** F-Droid's signature covers its whole list, so a shortened copy would be
refused, and a list of our own would need a key to make and keep safe.

## Putting it on a server

Each [release](https://github.com/togetherings-org/offline-android-apps/releases) has `offline-android-apps-<version>.tar` and its
checksum in `SHA256SUMS`. Inside are:

- `downloads/android/`, the page, to serve at `/downloads/android`. `apps.json` beside it lists the apps for programs to read: each one's
  ID and signer, and each file's version, checksum, oldest Android (`min_sdk`), and kinds of processor (empty means any).
- `fdroid/repo/`, the mirror, to serve at `/fdroid/repo`. F-Droid's list, whole, and the files for only our apps from F-Droid.
- `nginx.conf`, the settings for nginx ([`nginx/offline-android-apps.conf`](nginx/offline-android-apps.conf) here).

A [Faya Spot](https://github.com/togetherings-org/faya-spot) does this by itself. On another Internet-in-a-Box, download
both files into one folder, then run this there, to install or update it:

```sh
sha256sum -c SHA256SUMS && tar -xf offline-android-apps-*.tar && rm offline-android-apps-*.tar
sudo rm -rf /library/www/offline-android-apps
sudo mv offline-android-apps-* /library/www/offline-android-apps
sudo chown -R root:root /library/www/offline-android-apps
sudo cp /library/www/offline-android-apps/nginx.conf /etc/nginx/conf.d/offline-android-apps.conf
sudo nginx -t && sudo systemctl reload nginx
```

Then open `/downloads/android` on the server from a phone. To take it out, delete that folder and that file, and reload nginx.

**Coming from 0.2.0 or earlier,** when this was named Offline app store: also delete `/library/www/offline-app-store` and
`/etc/nginx/conf.d/offline-app-store.conf` before you reload nginx, since nginx refuses two sections for one address.

Always replace the whole folder. F-Droid offers whatever its list says is newest, so the list and the apps have to
change together. For another web server, the comments in `nginx.conf` say what it needs to do.

## How phones use the mirror

This comes from the code of F-Droid 2.0.3 and 2.1.0-alpha1. One phone has added a server this way
(December 2026). **Updating an app from it isn't tested on a phone yet.**

- **People add it once,** with a button on the page. F-Droid recognizes a store by its signature, not its address. So it
  sees the store it already has, and offers "Add mirror".
- **The button is an Android link that names the F-Droid app** (`intent://fdroid.link/#http://…`). F-Droid doesn't open
  `fdroidrepo://` links, and `fdroidrepos://` links always use HTTPS. Typing the address in F-Droid is the other way.
- **The whole phone has to use the server's Wi-Fi,** with mobile data off. Phones send F-Droid over mobile data when a Wi-Fi
  has no internet. An app that joins a Wi-Fi only for itself, such as the Faya Spot app, doesn't bring F-Droid along. The
  page says so.
- **It shows the whole store.** Apps that aren't on the server can't be downloaded offline, and the page says so.
- **It ignores a list that isn't newer than its own,** so a server with an old list does no harm, and its clock doesn't
  matter.
- **It tries `f-droid.org` first for the list,** then the other mirrors, about 20 of them. Offline, each has to fail before
  it reaches the server.
- **Only the full F-Droid app works.** F-Droid Basic refuses addresses without HTTPS.
- **`entry.jar` is the signed part.** It names the whole list, and smaller files in `diff/` that take a phone from an older
  list to this one. If one is missing, F-Droid gives up instead of trying another mirror, so they're all here.

**Google's developer verification** starts reaching every way of installing apps in 2027. An app whose developer hasn't
registered then needs a setting on the phone, with a one-day wait, which the page explains.

### To test on phones

- Whether the button adds the server as a mirror, also on a phone that has never been online
- Whether F-Droid then updates an app from it with no internet, when the app was installed from the page
- How long F-Droid takes to give up on the real store's addresses first
- What it says when someone offline picks an app that the server doesn't have

## Languages

The page is in English and French. The words are in `page/index.html`, and each app's own description is in `apps.json`,
since F-Droid has only some of them in French. Change both languages together.

## Light and dark

The page is light or dark like the device. A server that lets people choose a theme for all its pages can pass the choice
on: its script calls `setPageTheme("light")`, `setPageTheme("dark")`, or `setPageTheme("auto")` on the page. Faya Spot's
toolbar does this.

## Changing the apps

The list is [`apps.json`](apps.json). There are no versions in it: each build gets the newest version of each app, for
32-bit and 64-bit phones. **To give servers newer apps, publish a new release.**

**An app that isn't on F-Droid** has a `release` with one exact file and its checksum. For a newer version, change its address,
checksum, version, and code. The build warns when there is one.

`signer` is the certificate an app is signed with. The build stops if it changes, since phones would refuse the update.

## Building it

Needs Linux, Python 3.9 or later, a Java runtime with `jarsigner`, `apksigner`, and nginx for the tests:

```sh
pip install fdroidserver
python3 -m unittest discover -s tests -p 'test_*.py'
python3 tools/build.py                                # the result is in dist/
python3 tests/check_build.py dist/offline-android-apps-*/  # its files, and how nginx serves them
```

It checks F-Droid's signature on its list, each app against that list, and who signed each app. GitHub does all this on
every pull request.

## License

What's in this repository is under the [MIT license](LICENSE). Each app has its own, and the page links to its source code.
