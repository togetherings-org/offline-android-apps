# Changelog

## 0.2.0

- The page is at `/app-store/`, no longer at `/apps/`, and its folder in the release is `app-store/`. The mirror's address stays
  the same, so phones that added it keep it.
- Four more apps: Kolibri, FairScan, Nextcloud, and DAVx⁵. The store is now about 600 MB. Kolibri isn't on F-Droid, so it's the
  file that its makers publish, and F-Droid can't update it. It's in `app-store/files/`.
- In `apps.json`, each file has a `path`, and `what` and `label` are in English and French.
- The page is in French too. It follows the phone's language, and a link at the top changes it.
- A server can choose the page's theme, light or dark (`setPageTheme`). Without that, the page is like the device, as before.
- The page says to join the Wi-Fi in the phone's settings and turn off mobile data before adding the server to F-Droid.

## 0.1.0

- A page of Android apps to install from a local server with no internet: F-Droid, LocalSend, and PaperKnife+.
- A mirror of the F-Droid store with only those apps, so the F-Droid app can update them from the server.
- Settings for nginx, and releases with everything in one file.
