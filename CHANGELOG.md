# Changelog

## 0.1.2 (first public prerelease candidate)

- Expose each switch label as a HomeKit configured name, preserving existing service and characteristic IDs. Verified on an existing Apple Home pairing after upgrade.
- Use Home Assistant’s shared mDNS responder so the bridge can reload without disrupting other HomeKit bridges. Verify persistence across reload and Core restart.
- Package one grouped accessory with independently controlled switches, with documented installation, troubleshooting and local tests.

The 0.1.0 and 0.1.1 builds were private prototypes, not public releases.
