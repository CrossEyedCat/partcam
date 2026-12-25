# Attribution for the sample set and the evaluation data

**In this repository and in the app** (`web/sample/`), not under the MIT licence of the code:

- `thingiprint-80.partcam` holds one small picture (our own render), the name and the size of each of the 80 objects below that are not under the GPL, and a network trained on renders of the 87 objects. Each picture keeps the licence of its model.
- `photos/` holds 15 ThingiPrint photos of five objects, CC BY 4.0, encoded again as JPEG.

**Only for the experiment with a tuned encoder** (docs/RESULTS.md): 1,680 Thingi10K models, listed with author, licence and source in `docs/finetune_models.csv`. Neither the models nor the tuned weights are published.

**Only for evaluation**, not in this repository; `scripts/download_thingiprint.py` fetches it:

- **ThingiPrint**, revision `233206aa583353b2b8b9175f0e5200942bbc0ff5`, https://huggingface.co/datasets/fanismathioulakis/thingiprint. Mathioulakis et al., *Classifying Novel 3D-Printed Objects without Retraining*, arXiv:2603.07465. Photos: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
- **Meshes and renders**: each keeps the licence of its Thingiverse original, listed below. The meshes come through Thingi10K (Qingnan Zhou and Alec Jacobson, https://github.com/Thingi10K/Thingi10K).
- Objects with a non-commercial licence are not used at all. 87 objects remain.
- Changes: none to the files. Photos are cropped and scaled in memory during evaluation.

| ID | Title | Creator | Licence | Source |
|---|---|---|---|---|
| 34785 | Spiral bevel gear | GeneralRulofDumb | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:10955 |
| 36069 | Coin Sorter and Counting/Wrapping Tubes | HPaul | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11322 |
| 36086 | Coin Sorter and Counting/Wrapping Tubes | HPaul | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11322 |
| 37009 | Enlightened Horns | Sybren | [GNU - GPL](https://www.gnu.org/licenses/gpl-3.0.en.html) | https://www.thingiverse.com/thing:11599 |
| 37213 | 3D-Printable Laser Cutter | peter_ | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11653 |
| 37215 | 3D-Printable Laser Cutter | peter_ | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11653 |
| 37217 | 3D-Printable Laser Cutter | peter_ | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11653 |
| 37219 | 3D-Printable Laser Cutter | peter_ | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11653 |
| 37223 | 3D-Printable Laser Cutter | peter_ | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11653 |
| 37225 | 3D-Printable Laser Cutter | peter_ | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11653 |
| 37227 | 3D-Printable Laser Cutter | peter_ | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11653 |
| 37229 | 3D-Printable Laser Cutter | peter_ | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11653 |
| 37272 | Shower Handle Holder | Tinkerer | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11663 |
| 37275 | R. Maker - Mark I | Mr_MegaTronic | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11654 |
| 37276 | R. Maker - Mark I | Mr_MegaTronic | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11654 |
| 37278 | R. Maker - Mark I | Mr_MegaTronic | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11654 |
| 37282 | R. Maker - Mark I | Mr_MegaTronic | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11654 |
| 37283 | R. Maker - Mark I | Mr_MegaTronic | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11654 |
| 37284 | R. Maker - Mark I | Mr_MegaTronic | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11654 |
| 37285 | R. Maker - Mark I | Mr_MegaTronic | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11654 |
| 37286 | R. Maker - Mark I | Mr_MegaTronic | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11654 |
| 37287 | R. Maker - Mark I | Mr_MegaTronic | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11654 |
| 37288 | R. Maker - Mark I | Mr_MegaTronic | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11654 |
| 37289 | R. Maker - Mark I | Mr_MegaTronic | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11654 |
| 37304 | Toy Train for Wood Tracks | sconine | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11672 |
| 37384 | Squirrel | MBCook | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11705 |
| 37506 | Filament Colorizer - Marker Holder For 3mm filament | cyclone | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11742 |
| 37568 | iSight Clamp for ToM | quadrivia | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11761 |
| 37569 | iSight Clamp for ToM | quadrivia | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11761 |
| 37620 | Laser Chess | colah | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11782 |
| 37621 | Laser Chess | colah | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11782 |
| 37622 | Laser Chess | colah | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11782 |
| 37627 | Laser Chess | colah | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11782 |
| 37743 | Robot Head TP Holder | jag | [Public Domain](https://creativecommons.org/licenses/publicdomain/) | https://www.thingiverse.com/thing:11814 |
| 37744 | Robot Head TP Holder | jag | [Public Domain](https://creativecommons.org/licenses/publicdomain/) | https://www.thingiverse.com/thing:11814 |
| 37745 | Robot Head TP Holder | jag | [Public Domain](https://creativecommons.org/licenses/publicdomain/) | https://www.thingiverse.com/thing:11814 |
| 37746 | Robot Head TP Holder | jag | [Public Domain](https://creativecommons.org/licenses/publicdomain/) | https://www.thingiverse.com/thing:11814 |
| 37750 | Robot Head TP Holder | jag | [Public Domain](https://creativecommons.org/licenses/publicdomain/) | https://www.thingiverse.com/thing:11814 |
| 37765 | Recorder (instrument) | cymon | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11796 |
| 37766 | Recorder (instrument) | cymon | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11796 |
| 37825 | Minecraft Creeper | kyle170 | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11825 |
| 37841 | Dirt Tire and Rim | JimmyDean | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11776 |
| 37866 | Stacking Logs for a Log Cabin | sconine | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11835 |
| 37879 | Functional Differential Gear System | Thing-O-Fun | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11836 |
| 37880 | Functional Differential Gear System | Thing-O-Fun | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11836 |
| 37881 | Functional Differential Gear System | Thing-O-Fun | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11836 |
| 37887 | Functional Differential Gear System | Thing-O-Fun | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11836 |
| 37888 | Functional Differential Gear System | Thing-O-Fun | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11836 |
| 37928 | Functional Differential Gear System | Thing-O-Fun | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11836 |
| 37964 | Mbot Logo Transformer | Plasticguy | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11855 |
| 37965 | Mbot Logo Transformer | Plasticguy | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11855 |
| 37966 | Mbot Logo Transformer | Plasticguy | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11855 |
| 37969 | Mbot Logo Transformer | Plasticguy | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11855 |
| 37972 | Mbot Logo Transformer | Plasticguy | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11855 |
| 37989 | Geordi La Forge&#039;s Visor (Star Trek) | MrJohn | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11860 |
| 37991 | Functional Differential Gear System | Thing-O-Fun | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11836 |
| 38035 | Demon tail for Halloween costume. | GeekyDad | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11869 |
| 38066 | Hook for hanging pots and pans | PolygonPusher | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11882 |
| 38091 | Geordi La Forge&#039;s Visor (Star Trek) | MrJohn | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11860 |
| 38094 | Recorder (instrument) | cymon | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11796 |
| 38112 | Boston Row House (aka: brown stone) | sconine | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11673 |
| 38261 | Umbrella stay tip | Stephenwinter | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11934 |
| 38464 | Cable Chain | RotoScan | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:11978 |
| 39050 | Snowflake | JonMonaghan | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12034 |
| 39084 | Spiral Lightbulb Sculpture | benglish | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:12108 |
| 39109 | basic receptacles | MakeALot | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12120 |
| 39150 | Parametric Round Box | camperking | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12134 |
| 39152 | Parametric Round Box | camperking | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12134 |
| 39159 | basic receptacles | MakeALot | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12120 |
| 39163 | Orchid | renejsanchez | [GNU - GPL](https://www.gnu.org/licenses/gpl-3.0.en.html) | https://www.thingiverse.com/thing:12137 |
| 39164 | Orchid | renejsanchez | [GNU - GPL](https://www.gnu.org/licenses/gpl-3.0.en.html) | https://www.thingiverse.com/thing:12137 |
| 39165 | Orchid | renejsanchez | [GNU - GPL](https://www.gnu.org/licenses/gpl-3.0.en.html) | https://www.thingiverse.com/thing:12137 |
| 39166 | Orchid | renejsanchez | [GNU - GPL](https://www.gnu.org/licenses/gpl-3.0.en.html) | https://www.thingiverse.com/thing:12137 |
| 39168 | Orchid | renejsanchez | [GNU - GPL](https://www.gnu.org/licenses/gpl-3.0.en.html) | https://www.thingiverse.com/thing:12137 |
| 39179 | basic receptacles | MakeALot | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12120 |
| 39180 | basic receptacles | MakeALot | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12120 |
| 39181 | basic receptacles | MakeALot | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12120 |
| 39182 | basic receptacles | MakeALot | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12120 |
| 39202 | basic receptacles | MakeALot | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12120 |
| 39208 | MK7 Stepstruder Filament Drive Block | hoeken | [GNU - GPL](https://www.gnu.org/licenses/gpl-3.0.en.html) | https://www.thingiverse.com/thing:12147 |
| 39245 | basic receptacles | MakeALot | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12120 |
| 39344 | Robot Toy #A | tekeian | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:12180 |
| 39345 | Robot Toy #A | tekeian | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:12180 |
| 39358 | 4-Color Self-Portrait | br3ttb | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:12182 |
| 39369 | basic receptacles | MakeALot | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12120 |
| 39370 | basic receptacles | MakeALot | [Creative Commons - Attribution](https://creativecommons.org/licenses/by/4.0/) | https://www.thingiverse.com/thing:12120 |
| 39442 | Screwless Heart Gears | emmett | [Creative Commons - Attribution - Share Alike](https://creativecommons.org/licenses/by-sa/4.0/) | https://www.thingiverse.com/thing:12208 |
