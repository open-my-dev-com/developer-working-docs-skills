# Icons of the diagrams

Every node and component has an icon from its kind. Name another with `icon` when it says
more; find names with `render_spec.py --icons WORD` (the whole Lucide set is in the skill;
do not read `icons.json`). Never write SVG yourself.

The cloud providers' own icons make a diagram easier to read for people who know them, and
the providers allow them in architecture diagrams, but they publish them under their own
terms, so this skill carries none. Ask the user **once** whether they will download the
provider's official icon package:

- **Yes.** They download it from the provider's own page (AWS Architecture Icons, Azure
  architecture icons, Google Cloud icons), accepting the terms there, and give you the
  file. Take only the icons the design uses:

  ```bash
  python3 <skill-dir>/scripts/vendor_icons.py find <package.zip> rds
  python3 <skill-dir>/scripts/vendor_icons.py add docs/design/architecture <package.zip> "<entry>" --key aws-rds --vendor "Amazon Web Services"
  ```

  Then use `"icon": "pack:aws-rds"`. The icon is shown unchanged and the document credits
  the provider. Do not recolor, crop or redraw a provider's icon.
- **No.** Record `"vendor_icons": "declined"` in `project.json` and do not ask again. The
  document is complete without them: each thing shows the icon of its kind and the
  provider's service name in words. If they change their mind later, add the icons and
  render again; nothing else changes.

Never fetch icons from a website, and never take them from anywhere but a package the user
gave you for this.
