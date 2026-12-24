# West of House

**Illustrated Interactive Fiction**

A classic text adventure, newly illustrated.

You are standing in an open field west of a white house, with a boarded front door.

(There is a small mailbox here.)

---

The Great Underground Empire has been extensively renovated. The puzzles remain fiendish, the prose remains dry, and the grues remain uninterested in your welfare. We have, however, taken the liberty of providing pictures.

*West of House* is the classic text adventure, still driven by its parser and still perfectly willing to let you do something inadvisable with a sharp object. The mouse is present as a convenience, not a requirement. Clicking an object will offer a few sensible actions and type them for you. Typing remains the superior (and more dangerous) option.

The illustrations are static, deliberate, and free of unnecessary animation. They exist to show you the world the text has always described, not to replace it.

Graphics are atmospheric.  
Text is authoritative.  
The parser is still in charge, and it has not gotten any more forgiving.

---

Written for the Zephyr-80 and KonaOS.

The leaflet has been updated. The rest of the empire is under construction.

*Inspired by the work of Infocom. All trespassers will be eaten.*

---

## Building for Zephyr-80

The game builds with the published
[KonaOS dev kit](https://github.com/dumaiss/KonaOS/releases/tag/sdk-0.3.0).
Clone with `--recurse-submodules`, open the folder in VS Code and choose
**Dev Containers: Reopen in Container**. Then build the reporting story and the
application in its terminal:

```sh
make -C libzvm story
make -C app
```

To play the result on the KonaOS desktop, run this in the container, open
<http://localhost:6080> (password `vscode`) and start `WOH` from the `fs` card:

```sh
/opt/kos-mame/start-desktop.sh -video soft -carddir "$PWD/app/build/WestOfHouse"
```

To build without the container, install SDCC 4.5, GNU Make, a C compiler and
Python 3, then fetch the same SDK release before the two `make` commands:

```sh
python3 -m pip install -r tools/assets/requirements.txt
python3 tools/sdk.py
```

[sdk.mk](sdk.mk) pins the kit version. To move to a new kit, change it there
and in `.devcontainer/`.

See [asset maintenance](assets/README.md) for add/edit/remove workflows and
[developer documentation](docs/README.md) for source analysis.
The complete deployment
bundle is `app/build/WestOfHouse/`: `WOH.APP`, `woh.exe`, `WOH.KPR` and `SHA256SUMS`.
The interpreter executes from permanent RAM and accesses the preloaded story
through mapped RAM. See [application build and deployment](app/README.md).

## Origins and Acknowledgments

West of House is an independent, illustrated adaptation of Zork I, originally created by Marc Blank, Dave Lebling, Bruce Daniels, and Tim Anderson, and published by Infocom.

The original Zork I source code was made available under the MIT License by Microsoft, Xbox, and Activision in November 2025. This project builds upon that work with original illustrations, graphical interaction, audio, and integration with KonaOS.

Our thanks to the original Infocom team for creating a world that remains worth exploring more than four decades later.

West of House is an independent project and is not affiliated with or endorsed by Microsoft, Activision, or the original creators.

The original Infocom source is preserved
in the [`dumaiss/zork1`](https://github.com/dumaiss/zork1) submodule, forked
from [`historicalsource/zork1`](https://github.com/historicalsource/zork1).
