# Changelog

## 0.2.0

- The page is at `/app-store/`, no longer at `/apps/`, and its folder in the release is `app-store/`. The mirror's address stays
  the same, so phones that added it keep it.
- The page is in French too. It follows the phone's language, and a link at the top changes it.
- A server can choose the page's theme, light or dark (`setPageTheme`). Without that, the page is like the device, as before.
- The page says to join the Wi-Fi in the phone's settings and turn off mobile data before adding the server to F-Droid.

## 0.1.0

- A page of Android apps to install from a local server with no internet: F-Droid, LocalSend, and PaperKnife+.
- A mirror of the F-Droid store with only those apps, so the F-Droid app can update them from the server.
- Settings for nginx, and releases with everything in one file.
