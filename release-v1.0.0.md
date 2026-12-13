# HBAC 1.0.0

The first stable HBAC release brings both Braumeister transfer workflows into one Home Assistant integration. It includes [the touchscreen Upgrade Kit support from PR #1](https://github.com/DanielP-1337/Homebrew-as-Code/pull/1).

## Choose the right target

- **Classic Braumeister** — Review up to nine recipes, then explicitly confirm replacement of the controller’s entire recipe list. This requires the matching Speidel integration and Bridge.
- **Touchscreen Upgrade Kit** — Add one reviewed recipe with the local Speidel `add_kit_recipe` action. The controller assigns a new ID. HBAC reports the result and recipe counts after readback.

Brewfather, Brewer’s Friend, and BeerXML imports share a preview step. Importing and reviewing recipes leave the controller unchanged. The operating and help cards support eight languages.

## Upgrade from beta or the kit build

1. Let any active transfer finish and back up your Home Assistant configuration.
2. Install **HBAC v1.0.0** through **Settings → Marketplace**, then restart Home Assistant Core.
3. Update the existing JavaScript module in **Settings → Dashboards → Resources** to `/hbac/hbac-card.js?v=1.0.0`. Reload the browser.
4. Keep your existing HBAC entries, queues, and dashboard YAML. Verify the selected target and the queue before any transfer. Check the physical controller before retrying an unconfirmed upload.

For manual installation, verify the attached ZIP with its SHA-256 file and follow the [installation guide](https://github.com/DanielP-1337/Homebrew-as-Code/blob/v1.0.0/HBAC-HA.de.md). The [English setup guide](https://github.com/DanielP-1337/Homebrew-as-Code/tree/v1.0.0#install-or-update) and [validation record](https://github.com/DanielP-1337/Homebrew-as-Code/blob/v1.0.0/VALIDATION-HA.md) cover compatibility and prior hardware checks.
