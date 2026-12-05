# Ring cocoa_camera_v2 patch

Stop-gap Home Assistant custom integration that teaches the bundled
`ring-doorbell` library about the 2026 Ring Stick Up Cam (device kind
`cocoa_camera_v2`), which otherwise logs `Unknown kind: cocoa_camera_v2`
and gets no motion event, siren, battery or video capabilities.

The real fix lives in
[clumsyjedi/python-ring-doorbell@cocoa-camera-v2](https://github.com/clumsyjedi/python-ring-doorbell/tree/cocoa-camera-v2)
and is intended for upstream. Because `ring-doorbell` is baked into the HA
Core container image and HA will not reinstall a same-named package, this
integration instead appends the kind to the library's in-memory kinds list
at startup and reloads the Ring config entries.

## Install

1. Marketplace (or HACS) → custom repository → `clumsyjedi/ring-cocoa-patch` (integration)
2. Restart Home Assistant
3. Settings → Devices & Services → Add integration → "Ring cocoa_camera_v2 patch"

## Remove

Delete the integration entry (this restores stock behaviour live), then
uninstall. Remove once a Home Assistant release recognises the camera natively.
