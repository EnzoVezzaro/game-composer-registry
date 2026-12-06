# SNES homebrew video: registry intake

This is a source guide for the 15 games named in [Marvelous Gamers' SNES homebrew video](https://www.youtube.com/watch?v=F-eIl1CSreI), not a list of installable Kitty games. Timestamps identify the introductions in the video. Use the linked creator or publisher pages rather than third-party ROM mirrors.

Technical status below answers two questions: can we obtain an actual ROM, and
does it start and receive input in the Kitty player? The
[local run evidence](evidence/snes-homebrew-local.json) records the exact
ROM digests, observed frames and core checks. The environment used the Kitty
registry player on Chrome and Snes9x, not the desktop app's library importer.
No full playthroughs were attempted.

These sources are not live public catalog entries. Some releases are archives
or browser-delivered downloads that work only after the ROM is saved locally;
a download page isn't a direct ROM URL. Use a private world with the tested
file where applicable. See the [technical and separate public catalog
requirements](../CONTRIBUTING.md#technical-acceptance-games-and-emulators).
Neither ROM bytes, download tokens nor artwork are stored here.

| Video | Game | Source | ROM source and run status |
| --- | --- | --- | --- |
| [00:58](https://youtu.be/F-eIl1CSreI?t=58) | Nightmare Busters | [Pix'n Love / Aurora](https://nightmarebusters-rebirth.com/) (original and newer SNES edition information) | The video covers the older SNES cartridge. No direct ROM or local file for that edition was available for testing; the newer edition is different. |
| [02:21](https://youtu.be/F-eIl1CSreI?t=141) | Super Boss Gaiden | [Project site](https://superbossgaiden.superfamicom.org/) | The SNES cartridge ROM from the project ZIP started in Snes9x and received input. The separate SuperDisc version was not tested. |
| [03:47](https://youtu.be/F-eIl1CSreI?t=227) | New Super Mario Land | [Interview with developer](https://www.nintendolife.com/news/2019/11/feature_the_story_behind_new_super_mario_land_the_homebrew_marvel_intended_as_a_christmas_gift) | The developer interview documents a private fan remake. No official ROM source or available local file to test. |
| [05:00](https://youtu.be/F-eIl1CSreI?t=300) | Sydney Hunter and the Caverns of Death | [CollectorVision's SNES cartridge page](https://collectorvision.com/store/product/sydney-hunter-the-caverns-of-death-snes-cartridge-only/) | Official SNES cartridge source. No direct ROM or local file was available to test. |
| [06:29](https://youtu.be/F-eIl1CSreI?t=389) | Super Road Blaster | [SNES port source and build requirements](https://github.com/snesdev0815/SNES-SuperRoadBlaster/blob/9bbd04b85af4bf183533615e1a9a9023f558692a/README) | The code repository does not supply a standalone playable game. This port requires separate MSU video and audio; no complete Kitty-compatible game was tested. |
| [07:52](https://youtu.be/F-eIl1CSreI?t=472) | Super Bug Hunters | [MaxwelOlinda's release](https://maxwelolinda.itch.io/super-bug-hunters) | A ROM from the creator’s itch.io download started in Snes9x and received input. Use the downloaded file privately; the project page is not a direct ROM URL. |
| [09:07](https://youtu.be/F-eIl1CSreI?t=547) | Sure Instinct | [BennySnesDev's release and asset credits](https://bennysnesdev.itch.io/sure-instinct) · [MIT source license](https://github.com/BenjaminSchulte/SureInstinct/blob/90d70d4bfbf2921b2f8fee0c652523e2365598a7/LICENSE.md) | The creator offers a v1.0.2 ZIP. The browser download did not complete in this probe; no run was verified. |
| [10:24](https://youtu.be/F-eIl1CSreI?t=624) | Desolate | [Crisps' SNES release](https://crispulent-crisps.itch.io/desolate) | The creator's v1.1 ZIP contains a SNES ROM. It started in Snes9x and received input. |
| [11:35](https://youtu.be/F-eIl1CSreI?t=695) | Jet Pilot Rising | [Release thread posted on behalf of the author](https://forum.snesfreaks.com/viewtopic.php?f=157&t=13187) | The original release announcement supplies a ZIP. The extracted SNES ROM started in Snes9x and received input. |
| [12:29](https://youtu.be/F-eIl1CSreI?t=749) | Uwol: Quest for Money | [Alekmaul's SNES port](https://www.portabledev.com/jeux/supernes/uwol-snes/) · [The Mojon Twins' original](https://www.mojontwins.com/juegos_mojonos/uwol-quest-for-money/) | The author's SNES ZIP contains a ROM. The extracted ROM started in Snes9x and received input. |
| [13:32](https://youtu.be/F-eIl1CSreI?t=812) | Dottie Dreads Nought | [Goldlocke's release](https://goldlocke.itch.io/dottie-dreads-nought) | The creator's v1.1 ZIP contains a SNES ROM. It started in Snes9x and received input. |
| [14:46](https://youtu.be/F-eIl1CSreI?t=886) | Dottie Flowers | [Goldlocke's release](https://goldlocke.itch.io/dottie-flowers) | The creator offers a standard and a widescreen ROM. The standard v1.1 download started in Snes9x and received input. The widescreen variant wasn't tested. |
| [15:47](https://youtu.be/F-eIl1CSreI?t=947) | Eyra: The Crow Maiden | [Second Dimension's SNES cartridge](https://www.second-dimension.com/store/eyra-the-crow-maiden-snes) · [Official digital SNES edition](https://seconddimensionllc.itch.io/eyra-the-crow-maiden-snes-rom) | SNES digital ROM sold by the creator; no purchase or local ROM to test. |
| [16:54](https://youtu.be/F-eIl1CSreI?t=1014) | Unholy Night: The Darkness Hunter | [Blazepro's original SNES cartridge campaign](https://www.kickstarter.com/projects/1251527936/unholy-night-snes-fighting-game-console-cartridge) · [Contemporary coverage](https://www.nintendolife.com/news/2017/02/new_snes_fighter_unholy_night_takes_to_kickstarter_to_fund_cartridge_production) | The original campaign was for a cartridge. No direct ROM or local file was available to test. |
| [17:59](https://youtu.be/F-eIl1CSreI?t=1079) | Hind Strike | [SuperRetro16's launch trailer](https://www.youtube.com/watch?v=YU56ce0F410) | The publisher advertised it through SuperRetro16. No official standalone ROM or local ROM was available to test. |
