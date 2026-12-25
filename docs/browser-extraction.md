# Ordinary browser library extraction checkpoint

Spatial-Web owns the ordinary browser implementation in `browser/`. The reusable
SDK is `SpatialWebBrowser` 0.2.0 with CMake target `SpatialWeb::Browser`. Dockpipe
must continue shipping ordinary browsing as a built-in desktop feature; consuming
this SDK must not require spatial rendering, Cockpit or any game package.

This is a source/build/install checkpoint. Dockpipe still owns its admitted source
until the installed-SDK integration gate passes. The standalone `spatial-web` shell now uses this same component. This candidate
is not a CEF migration, hosted package release or native interaction qualification.
`extraction-provenance.json` identifies exact admitted source files and hashes.
Retire the originals only after the existing Dockpipe Browser tests pass through
the installed SDK and approved host adapters, with optional spatial packages absent.
No sibling-source imports are permitted in release consumers.

## Dependency map

| Area | Owner and boundary |
| --- | --- |
| Navigation, tabs, session profiles, history, permissions, downloads, capture/annotation, settings and extension installation | Spatial-Web browser library, retained from the current implementation |
| Browser icons | Neutral `BrowserHostServices::Icon` callback; browser-only Qt stroke fallback |
| Browser preferences | Neutral load/save `QJsonObject` callbacks; standalone default is bounded, locked, atomic `browser.json` under the consuming application's config directory |
| Application colors | Consuming application Qt palette; browser settings dialog derives light/dark colors itself |
| Desktop URL routing | Existing optional `BrowserLinkRouter`, explicit `ExternalOpener` callback and signals; host chooses whether to instantiate/register global handlers |
| Terminal transport, shell discovery and terminal widgets | Dockpipe/terminal components; no browser dependency despite their previous shared archive |
| Markdown/Mermaid preview | Separate document renderer; no browser-widget dependency |
| Content interpretation/discovery/media | Separate SpatialWeb::Composition SDK; optional SpatialWeb::Projection uses the installed SpatialPipe scene SDK |
| Workspaces, Git, containers, host execution, captures of native applications, games and engine rendering | Consumer/optional packages, excluded from the browser SDK |

The ordinary library links only Qt Widgets, Network, PrintSupport and WebEngine.
There is no ForgePipe, SpatialPipe, Cockpit, game, CLI or host-provider dependency.
A normal page/extension cannot obtain `BrowserHostServices` or arbitrary host access.
The service API is native application integration, never registered as a JS bridge.

## Host integration and compatibility

Configure host services on the application thread before constructing browser widgets.
The loader/saver must be supplied together; callbacks preserve failure outcomes and
must outlive their configuration. Dockpipe's consumer adapter maps the existing
`LauncherSettings` browser object and `CanvasIcons` to these neutral hooks. It must
preserve unrelated launcher settings and current browser preference values.

Browser SDK 0.2.0 adds session and trust APIs and changes `BrowserWidget`'s binary
layout. Rebuild native and Flatpak consumers against their respective exact SDK.
`BrowserLinkRouter::openInDockPipe` and the serialized destination value `dockpipe`
are legacy compatibility identifiers for the embedding browser destination; they
provide no Dockpipe runtime or privileged operation. Rename them only through an
explicit compatibility migration after consumers switch.

The default profile uses isolated temporary storage and session-only cookies. A
trusted host can supply `BrowserSessionOptions` with a private persistent directory
and a context identifier to save and restore HTTP and HTTPS tabs. A successfully
opened directory remains reserved until the browser process exits. Hosts can open
up to 128 persistent directories per process and can reopen a directory from a
fresh process after its prior owner exits. Extension popups are transient because
their navigation authority belongs to the live extension.
`saveSession()` writes browser tab and history metadata. Chromium manages its own
profile data. Profile-scoped CA certificates add trust alongside platform roots.
A page configuration callback runs before the first navigation. Native hosts can
set `allowExtensionInstallation` to false when only the renderer may use the
network. This blocks native installation and skips automatic restoration from
the local catalog. Tabs can move only between widgets with matching extension
policy.

### Using the browser

- A click can open a sign-in tab, including one that starts blank and navigates
  later. The new tab shares its opener's profile. A script can close its own
  child tab. Unsolicited popups remain blocked.
- F12, Ctrl+Shift+I or **Developer tools** opens an inspector below the page.
  Drag the divider to resize it. **Undock** opens a separate window and **Dock**
  returns it to the inspected tab. The host's page configuration still applies.
- Open **Extensions → Browse Chrome Web Store** or navigate to a listing.
  Use **Add to browser** above the page and review the requested permissions.
  Opening the manager alone starts no download. Extension compatibility depends
  on the Qt WebEngine build and supported Chromium APIs.

### Restricted profiles

In a persistent restricted context, **Extensions** offers **Review and trust**
for enabled local extensions. No extension is selected initially. The native
prompt shows the context identifier, package identity and permissions.
Choose **Revoke trust** to disable and unload a package here without changing
local enablement. Temporary restricted profiles have no grant store.

Hosts must give each distinct authority its own private storage and context ID.
Dockpipe scopes these by panel, node and pairing fingerprint. The SDK keeps
approvals in `extension-grants.json` beside the session metadata. Each grant
covers one installation and a digest of the private copy's file paths and
contents. On restart the browser rebuilds the copy and drops mismatched grants.
Local removal or disablement withdraws access through catalog notifications
with a five-second polling fallback. Replacing a package requires fresh review.
Each context can retain eight copies of at most 64 MiB each. The host remains
responsible for routing, network authorization and terminating the context
when connectivity or authorization is lost.

The installed CMake package pins the exact Qt version used to build the SDK.
Distribute matching Qt/WebEngine/Chromium runtime components and attribution through
the consumer's normal release process. The inherited source license is Apache-2.0;
Qt/WebEngine licensing remains artifact-specific and is not changed here.

## Validation and release gates

Root build/test workflows use scoped generated directories and do not install dependencies.
Tests include the inherited full browser lifecycle suite, package/CRX/store tests,
neutral host callback failures and installed-SDK consumer compilation/lifetime checks.
The independent consumer uses `find_package(SpatialWebBrowser)` from an install prefix;
it has no Dockpipe include paths, source linkage or optional spatial SDK.

An automated native X11 page-to-world fixture is qualified locally. Complete native
platform/runtime packaging proof, Dockpipe host-adapter parity, hosted binary delivery,
published catalog installation/update/removal/rollback and original source retirement
are outstanding gates. The local archive is hashed in the candidate manifest. A local offscreen test does not establish those outcomes.
