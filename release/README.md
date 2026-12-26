# Spatial-Web SDK release

Spatial-Web publishes composition/projection artifacts only. Browser native and
Flatpak artifact producers live in PipeBrowser.

Projection admission requires the exact published PipeBrowser 0.2.0 identity in
`projection-dependencies.lock.json`. Its missing browser entry intentionally blocks
release. `pipebrowser.lock.json` is absent until native SDK publication succeeds;
the consumer matrix reports that gate and skips native qualification.
The existing SpatialPipe, Scene and ForgePipe pins remain unchanged. Once admitted,
`candidate.yml` fetches all checksum-pinned binary SDKs and runs the test workflow,
including installed and relocated consumer proof, before explicit publication.
No local build constitutes hosted or native interaction qualification.

Browser downloads require SHA-256 and GitHub attestation from the owning
`browser-sdk.yml` dev publisher at the exact source revision before extraction.
The native tag and per-platform archive names are exact contracts; Projection
accepts only the same Linux browser identity. Offline admission and failure tests
run independently of whether a native release has been published.
