# Browser extraction ownership

The ordinary browser implementation, native and Flatpak SDK producers, and browser
regression tests now live in PipeBrowser, distributed by
`Dockpipe-Industries/dockpipe-packages`. Spatial-Web consumes the exact released
PipeBrowser 0.2.0 CMake package and `PipeBrowser::Browser` target. Compatibility
headers retain `SpatialWeb/Browser/` paths and established browser symbols.

Spatial-Web keeps its ordinary shell, spatial discovery, composition, projection,
and installed-consumer proof. Browser sign-in contexts, DevTools, popup session
policy, extension grants and host trust are owned and tested in PipeBrowser.
The consumer does not carry a fallback browser implementation.

`release/pipebrowser.lock.json` pins all native platform archive identities.
`release/projection-dependencies.lock.json` pins the Linux browser archive alongside
the spatial dependencies. CI downloads verified archives and tests against installed
SDK prefixes. Native interaction, hosted platform builds and local offscreen tests
are distinct qualification evidence. Original extraction attribution remains in
LICENSE, NOTICE and `extraction-provenance.json`.
