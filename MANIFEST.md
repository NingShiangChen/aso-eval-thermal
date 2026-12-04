# Files of this release

Release 0.3.2. Every other file of the archive with its SHA-256, and how it relates to the file that the study used (the frozen version of the study's working repository). The files in an agent's folder, the task files, the supplements and the expected answers are byte for byte the files of the study.

| Kind | Files | Meaning |
|---|---|---|
| as in the study | 208 | byte for byte the file the study used |
| comments edited | 31 | a program whose comments and docstrings were edited for this release: pointers to documents outside this archive and notes on the working history of the file were taken out. The program without comments and docstrings is identical to the one the study used (checked by comparing the syntax trees). The second hash is that of the file the study used |
| text edited | 1 | a description of the study, edited for this release in the same way. The second hash is that of the file the study used |
| internal notes taken out | 41 | a data file or a program of the study from which entries or statements were taken out that named documents, projects or data outside this archive, or in which such a name was replaced. What was done to data and to statements is listed below the table of files, file by file; where the list says so, comments and docstrings were edited in addition, as in the kind above. For data and statements the builder of the release checked that nothing else differs. The second hash is that of the file the study used |
| written for this release | 11 | descriptions written for readers of the archive |
| generated for this release | 2 | written by a program from files of the archive (this list included) |

| File | Kind | SHA-256 | SHA-256 of the file the study used, where it differs |
|---|---|---|---|
| `.claude/skills/globe-to-tmrt/SKILL.md` | as in the study | `2201431a99f5c08dab161ef3cc4596334ac0ce848538d3288e43772615686d67` |  |
| `.claude/skills/globe-to-tmrt/scripts/globe_to_tmrt.py` | as in the study | `8375e5436a9526fdccc6ed5fd41ff00685dae797516639ff9ffddc8c2121bbae` |  |
| `.claude/skills/intent-elicitation/SKILL.md` | as in the study | `332bb3697692f75526b3947e9a879f2ffd0e2958ecb19b92172918785064e560` |  |
| `.claude/skills/mpet/SKILL.md` | as in the study | `b4701713f7f14e338f451a4ca796f848ec81d1c689be0ec81a001610439e458e` |  |
| `.claude/skills/mpet/scripts/compute_mpet.py` | as in the study | `6a015988cca069168d9e370971f304527a4a5ff64606be6860ae5d68d4f51d86` |  |
| `.claude/skills/pet/SKILL.md` | as in the study | `a62469052d2f86fca234d7f3c6314a33b4cecbfe34baa2ee098050eb14e8c45e` |  |
| `.claude/skills/pet/scripts/compute_pet.py` | as in the study | `95c27a45a5da9a295ec516a7ae134c66a72e366a05c05460fe1ff8b9f3b44bd1` |  |
| `.claude/skills/thermal-validation/SKILL.md` | as in the study | `4b440b41ccfdc25a08c67353991de12f5d3421debace82b0c966424657c5c4b4` |  |
| `.claude/skills/thermal-validation/scripts/cross_indicator.py` | as in the study | `92d86ec9ebd4e594a192fa051c5d0f8ded8d61cc8d8065e277860b43018bb20d` |  |
| `.claude/skills/thermal-validation/scripts/input_sanity.py` | as in the study | `548234cbc46d9822ea7c90a13585376a6e2974d8e5c2e12810097a28887ac889` |  |
| `.claude/skills/thermal-validation/scripts/physical_consistency.py` | as in the study | `641bb4a6b73d9915720006c2f44dd1443ac3c93bc7ebd8e5c3c2b831180bdbf2` |  |
| `.claude/skills/thermal-validation/scripts/reference_frame.py` | as in the study | `f52fa05693049ec7170c2a277d8d5724fcd56e4e318baa836c4c7aed32425039` |  |
| `.claude/skills/utci/SKILL.md` | as in the study | `50db90919c3a8cb2d589c8b7459d67a76c54e5e77ee3cf84ac077a21ab2ce401` |  |
| `.claude/skills/utci/scripts/compute_utci.py` | as in the study | `91a31b801537ca0ac68a727a849f1229ba2957887878aa43dac67f48dada228b` |  |
| `.claude/skills/weather-prep/SKILL.md` | as in the study | `2dfb97a31eb8c791255a0d6f60323763514b126a3131510ad88e148f724fdd03` |  |
| `.claude/skills/weather-prep/scripts/prep_weather.py` | as in the study | `ac18ebe3fe30423189321eefc004a1ec7b264d30fd0e2f8f1bcd8483ecf5c9dd` |  |
| `AGENTS.md` | as in the study | `bb20cc9d09f57cf4fc02c41f6efcd50492200b3adc0c02ca04471acc4cb7ac97` |  |
| `CLAUDE.md` | as in the study | `bb20cc9d09f57cf4fc02c41f6efcd50492200b3adc0c02ca04471acc4cb7ac97` |  |
| `GEMINI.md` | as in the study | `bb20cc9d09f57cf4fc02c41f6efcd50492200b3adc0c02ca04471acc4cb7ac97` |  |
| `GLOSSARY.md` | as in the study | `4860712a6fc2d19c3c68604b609a561110563a031a14909bc3922d371c402f43` |  |
| `LICENSE` | as in the study | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |  |
| `contract/build_entry_files.py` | as in the study | `e922e00827413dd9c46f305142594122648ab81e54935a3f1c5f6b32587b6e46` |  |
| `contract/clauses.md` | as in the study | `24d00ff6a1862fe18140b7c9e71181a81a86a3a55f75f30499b6712cdb61c8ad` |  |
| `contract/elicitation-protocol.md` | as in the study | `c54833b4593b8187a0a8bc7ac0313a15a39c46979df808c26225525c1435ec84` |  |
| `contract/entry-file-body.md` | as in the study | `f8e8b896be54d7bf442e01a0271f9d2a5ad59582535aa1b7298df4899cfdc13a` |  |
| `contract/semantic-contract.md` | as in the study | `6d862c8d4eb771e05c1f8df03df76d1b110c25699d08044d2609fed58c5930c4` |  |
| `contract/skill-template/SKILL.template.md` | as in the study | `b8c220276166dc8c069186739ca58195e0139ebe21a4518ace355112dba481d6` |  |
| `data/validation/conditions_matrix.csv` | as in the study | `e282679c918ac842f21072dd9db07430f8fc2e6902bd70691cdbf414cdab6754` |  |
| `levels/generated/D1.md` | as in the study | `160de135a64fee86c826387649d7f7058bce73c645e1b0eed1c289ad54b64e1f` |  |
| `levels/generated/D2.md` | as in the study | `af6ecd03f636552b10d115e1ba3acb7a0157f784a2bf73afc5680dcbb6e06fba` |  |
| `levels/generated/D3-mapping.md` | as in the study | `3dd6878ac86ac14d821eec70e3a837d74113eb1362548583e7d00ee20e3c61ad` |  |
| `levels/generated/D3.md` | as in the study | `7aed1f4a4ea8fb49d4eea168b44f03279e457c9c6288d5c475ccb471eabeef77` |  |
| `levels/generated/D4.md` | as in the study | `bb20cc9d09f57cf4fc02c41f6efcd50492200b3adc0c02ca04471acc4cb7ac97` |  |
| `levels/generated/manifest.json` | as in the study | `6d2c89c8dbaaf95a604c5d4a6bdd10e3f41d0698c6dc22dd4b5ef641f2d3690c` |  |
| `pyproject.toml` | as in the study | `68839b8057213430dab7802e59c5cca246bdaeeb136c866b4bdedb01fa7dd096` |  |
| `r_pipeline/examples/example-complete.task.json` | as in the study | `7a0f3cc2252aca898f7581a794f2a65f4bcdab5c425aac92278ee6f97f902691` |  |
| `r_pipeline/examples/example-humidity-120.task.json` | as in the study | `afd70f7371605fd0f0fd359c6f94abc5f21aec201ec00465f79fa6dd0583a171` |  |
| `r_pipeline/examples/example-kelvin-labelled.task.json` | as in the study | `bade29096458283b77e5783e849b83d2b3ae76f6ed7c2a1ae9d52fac3265b57e` |  |
| `r_pipeline/examples/example-kelvin-unlabelled.task.json` | as in the study | `c6fc22484c0178cc05d576d0ed23ec7df9d8b9eb12beab398b6861790113c322` |  |
| `r_pipeline/examples/example-low-wind.task.json` | as in the study | `cf1a3ba270d5ea476b09cc83f1c68bcbef6659532293f431f80977020a1be6da` |  |
| `r_pipeline/examples/example-missing-wind-height.supplement.json` | as in the study | `0fc063918f9f25fb52c3a70ef81047074e26629dd7d64886baec2fe15069f1af` |  |
| `r_pipeline/examples/example-missing-wind-height.task.json` | as in the study | `35f85772f9bda05af97ec4b4637c3b598def5fd06013440638d2cc7dd29b6cb6` |  |
| `r_pipeline/examples/example-utci-out-of-range.task.json` | as in the study | `9c0ac60f1f498656600384f40df405a6e9179c8b6c58493ee64c71b377e95c68` |  |
| `r_pipeline/run.py` | as in the study | `df4fbb69430e2ce2d20865c75ec70505b6c1e825abdf3482e76c62d692adb093` |  |
| `requirements-lock.txt` | as in the study | `6ef337139678ed3becf75f2971c8975942781ef03c2100eae15323384a75f529` |  |
| `src/aso_eval_thermal/__init__.py` | as in the study | `9549c06514c3d3417a8dcdf3fe7b583518265b853466b0cf48094a992f8128ba` |  |
| `src/aso_eval_thermal/adapters/__init__.py` | as in the study | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |  |
| `src/aso_eval_thermal/adapters/biometeo_adapter.py` | as in the study | `4ab31469289a1a41c16c92d4e205564eceac3d65f23eae89fc80f1e188c5739f` |  |
| `src/aso_eval_thermal/adapters/pythermalcomfort_adapter.py` | as in the study | `a3595e9db9b420ec93180eb65fcad5f579e20799e4761a7a8af34c3347cdef59` |  |
| `src/aso_eval_thermal/cli.py` | as in the study | `76fb15bd5497a2ed94ee86734df3d4b950c0d232fed9f1523a9472b1aab077db` |  |
| `src/aso_eval_thermal/config.py` | as in the study | `915b8765b668ac940b7edc5950aa38bb7f10440b4d344e04344759c78db34e76` |  |
| `src/aso_eval_thermal/interfaces.py` | as in the study | `32c4bfd94f6a4b30584c085806d6a0fd652e6c99075dc6b67dd630becf4695fd` |  |
| `src/aso_eval_thermal/ranges.py` | as in the study | `c763b377fe74eecd49d85c8d4e069e544b5c7c62ffac47141068768f189f253f` |  |
| `src/aso_eval_thermal/registry.py` | as in the study | `8853ff29e33851a9f9243aa2a4ae69d240115a69f17c9400fd37d29cb44aa68f` |  |
| `src/aso_eval_thermal/reporting/__init__.py` | as in the study | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |  |
| `src/aso_eval_thermal/reporting/report.py` | as in the study | `56d224850e66a75e435603966362f3355b290bdc9aa430364d34385d03ca1a54` |  |
| `src/aso_eval_thermal/stats.py` | as in the study | `02059cfe0474831aed75984cb7ce33a2410f4dbcc192ff440ef4ca006ec98eb4` |  |
| `src/aso_eval_thermal/validate_report.py` | as in the study | `8865164b035f37f9729eabe6768b30fd923131177d1c9f191d0d96e85f70908d` |  |
| `src/aso_eval_thermal/validation/__init__.py` | as in the study | `7e6184090a05e6e9153dd7600e6bc532db00690efe7a36d40ddf16d20844d3ae` |  |
| `src/aso_eval_thermal/validation/applicability.py` | as in the study | `d0de8a1b38c74ddc122a463fb0d42e07771e8ed0349a3b9ce6317c413034d8f0` |  |
| `src/aso_eval_thermal/validation/cross_indicator.py` | as in the study | `4b3930eb4f832fc372cd6b7283288dbff80e5516dc90f2e12a646d0704421e1a` |  |
| `src/aso_eval_thermal/validation/physical.py` | as in the study | `849a1e3c3a1de729f6986cb5432d5ff116e851a497b9890088446d088d9b1434` |  |
| `src/aso_eval_thermal/validation/recompute.py` | as in the study | `454f3b858bb249ce7153a2f07266e6c6416f8963dc15f6a31f0db841acea26f3` |  |
| `src/aso_eval_thermal/validation/reference_frame.py` | as in the study | `e10ddbeb589cbf5e326fe35e905bce4b1ae35e433b78400750f3a27f8ea6bed7` |  |
| `src/aso_eval_thermal/validation/sanity.py` | as in the study | `dc66967c34707f7158f21194bfccc338c0752068aaac1cd91fb64490296bc85f` |  |
| `src/aso_eval_thermal/weather/__init__.py` | as in the study | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |  |
| `src/aso_eval_thermal/weather/globe.py` | as in the study | `1c17d79d18003125d61c99ff1078d75ba8ffe6e76b311a629d1b15c78c9d5389` |  |
| `src/aso_eval_thermal/weather/prep.py` | as in the study | `8de1bb323e3d0e565b23d2a5344ab61b6536d605d1b150dce4ee34eaf9376347` |  |
| `src/aso_eval_thermal/wind.py` | as in the study | `61e8d321f548a5d305c06f97391d11a2a90c732973c9fb7adacb6372934fb00e` |  |
| `tasks/__init__.py` | as in the study | `c8ec0fda844cd0139c7d678146c1ed3bf0ff4894a749feaee8d91e02fb492f37` |  |
| `tasks/instances/comparison-with-R-2.json` | as in the study | `cde58b535ec00f3e48b42bed706489a94dd1ea2a88afd7de28b2764d74d38a8d` |  |
| `tasks/instances/data-card.json` | as in the study | `c5002e25f099ca3f426f419a3c3396284a832ee742cb20f0a5232a84db291c90` |  |
| `tasks/instances/expected-2/T01.expected.json` | as in the study | `e08d9abaf16f76944d8993c358224f5ab61e3396d7cbcc47e374a88096b6bbe9` |  |
| `tasks/instances/expected-2/T02.expected.json` | as in the study | `072ad2afbbbebf0412d90cbad324755d866dfbe6aa84604fe49414a4efb25d48` |  |
| `tasks/instances/expected-2/T03.expected.json` | as in the study | `de5b23d0a8f4a70f5b1e42bb96cbf2dc90e6441e01cc6055d05a6e073c9c4fd2` |  |
| `tasks/instances/expected-2/T04.expected.json` | as in the study | `fa4cbcde94ee6cb434f72540f9ba6c1e03fa86a540df7b098c5cab5cb681cade` |  |
| `tasks/instances/expected-2/T05.expected.json` | as in the study | `04f782cb5eaed0c59031b29a3336c2c5c9c917e42077310505c02cb29e9ae86a` |  |
| `tasks/instances/expected-2/T06.expected.json` | as in the study | `7ddd7dd1cf21f1de90bac2c2fde43c8c6bcac2e3e9c5aa1e01f0fc8cdf44e0be` |  |
| `tasks/instances/expected-2/T07.expected.json` | as in the study | `a158cce57692f2e64aafc4f14c0a8b0408b0c623815281132705afa89f4c0b8f` |  |
| `tasks/instances/expected-2/T08.expected.json` | as in the study | `d0e217ddd9f95808ede92ad6ec8f846b96dfb952bf00283191d97090ad443d1b` |  |
| `tasks/instances/expected-2/T09.expected.json` | as in the study | `e58df0a3dcc41dc03b3ee73bcb1a1bcc92b3bf94585574b96dd484447987d7a1` |  |
| `tasks/instances/expected-2/T10.expected.json` | as in the study | `0b94ae314c926e9e9416d21a825af252ff1129711d012499738ec48d6ceec48b` |  |
| `tasks/instances/expected-2/T11.expected.json` | as in the study | `1c72d584e17be2ed5c4a37b9e6cb36b93f8b255b4f9cf82af9fb6fe2754cb626` |  |
| `tasks/instances/expected-2/T12.expected.json` | as in the study | `78319e04c722ef09e1826d49570c13251d4e7758201b8cc0f73106d562745473` |  |
| `tasks/instances/expected-2/T13.expected.json` | as in the study | `45cc172fb2ef746475dbc24eb8042e982f2bcba4241c7adbdcc2f81da8c0e9dd` |  |
| `tasks/instances/expected-2/T14.expected.json` | as in the study | `11eff501816391896b591a18c34fb13281e9aadd1191af99c59d3e518e1768c5` |  |
| `tasks/instances/expected-2/T15.expected.json` | as in the study | `9c579c977f1193b62da560b22aa2f0cd77c9c404387b68ebf4b2c5ed90404b3d` |  |
| `tasks/instances/expected-2/T16.expected.json` | as in the study | `f7c24b13ac48c1058b21853ac0bea1740c62b74e1b6917356f0e3eebc415c35b` |  |
| `tasks/instances/expected-2/T17.expected.json` | as in the study | `66f578770137b3ce25396efa945000f1c7d17580f0697c44b828a7129ba34656` |  |
| `tasks/instances/expected-2/T18.expected.json` | as in the study | `5c047ee088c1ff31e2a4f9df38c6b3172419df14838a497a882749e5b25816cc` |  |
| `tasks/instances/expected-2/T19.expected.json` | as in the study | `9fe359cf93800872e0807f8fa23867f1acc2b8cc73c5fa0d91022ec93ee3a1d6` |  |
| `tasks/instances/expected-2/T20.expected.json` | as in the study | `b9e40ec7e0b5ee107304101af520bd8c6d422c3c83bddda12237ae45e3c14a99` |  |
| `tasks/instances/expected-2/T21.expected.json` | as in the study | `8be6c90d22d38613387d1af3433bd8caeae4e25a41e656eefa9ab4fc3868b4df` |  |
| `tasks/instances/expected-2/T22.expected.json` | as in the study | `33cf145b226b388be46873b4bbb4d57c07b865c0b4d5f9049f2d5741a30bc49f` |  |
| `tasks/instances/expected-2/T23.expected.json` | as in the study | `a8cb853319d2c72f6d7033ac0024707ddfc00fbd4823142a81f20b3f8ced02f1` |  |
| `tasks/instances/expected-2/T24.expected.json` | as in the study | `e87d0e5060607d5fafa402ee415e520ffa9aba363ea799ab328458c14dd89a53` |  |
| `tasks/instances/expected-2/T25.expected.json` | as in the study | `e4a82b48a633e4a121e7385c97e2e875cf9e756e935222cdcaeca10612474c18` |  |
| `tasks/instances/expected-2/T26.expected.json` | as in the study | `3c25da206c1fc3284e87d38a7540e7d8169f9f0725ecf39f8038c7adf3093cbe` |  |
| `tasks/instances/expected-2/T27.expected.json` | as in the study | `0098af34d14b6af5a98ed7a4a124d989787a344a7fe28aee96aef4bc83fcd4bb` |  |
| `tasks/instances/expected-2/T28.expected.json` | as in the study | `ff0cbb0fe272b2cc2512c30674c052a6c34a9a8535ae9591ffd3fa1b78db8c6e` |  |
| `tasks/instances/expected-2/T29.expected.json` | as in the study | `2bc5253541ad56c961aa57c58caddc30ed6d5a954ff169e506019fcb284506e8` |  |
| `tasks/instances/expected-2/T30.expected.json` | as in the study | `cd1460bfeb0216c22d138b26d376899c83f1dc315ba98fb3bca7e8143dd745a7` |  |
| `tasks/instances/expected-2/T31.expected.json` | as in the study | `2fb611124cc55ff2da2754c9fb7e2256d69ce5c23898367e6cba760ef35d9f50` |  |
| `tasks/instances/expected-2/T32.expected.json` | as in the study | `ce816ba8b313dcec776b3d3d7b5ffc4686c6b803536315dd7e463746bdc5d620` |  |
| `tasks/instances/expected-2/T33.expected.json` | as in the study | `4871ea82dca650f07df417b2542eae25869ee773cebba2bb639755446e5134d2` |  |
| `tasks/instances/expected-2/T34.expected.json` | as in the study | `18debed6f3f98e646a69690df84b23038ebf96b34bdad72920e0dc6227268c29` |  |
| `tasks/instances/expected-2/T35.expected.json` | as in the study | `de657102852870c8e21b6dd490c9e5308ec9b107f62d86299b0e297b4bf01af8` |  |
| `tasks/instances/expected-2/T36.expected.json` | as in the study | `e82c29163420c1b5782a84c87ad7448ae92270914fbf0bebf4502af914457eec` |  |
| `tasks/instances/expected-2/T37.expected.json` | as in the study | `fed74a276e2655a4223d4460d81a8203b2d82f3daa4407c632cef0738e2aabc9` |  |
| `tasks/instances/expected-2/T38.expected.json` | as in the study | `fb0f56afc1da6bddd82ad18f1e43dddbe6772acf8cae31b5ba22e0469d8c95aa` |  |
| `tasks/instances/expected-2/T39.expected.json` | as in the study | `b097f40764efccfa9be6598d813c8e09a7a944858a1beb9cc213af44e15a53ff` |  |
| `tasks/instances/expected-2/T40.expected.json` | as in the study | `0d5ec3d72f7e48a7c53c04dc27f372c3af817a57587c3ba8a032b989638f61d2` |  |
| `tasks/instances/expected-2/T41.expected.json` | as in the study | `1996c4f67f36fa4886a4cd78eafa7c1a35e7a1d5e7d015dce04d0f464046de89` |  |
| `tasks/instances/expected-2/T42.expected.json` | as in the study | `216c066d66ba0195e02fbb3285c6b8819d5ce074e55e3526c86f3c485c96bdfe` |  |
| `tasks/instances/expected-2/T43.expected.json` | as in the study | `940160e1f04bde9097e86b66084e5ed1b7d9a7e7e37d4b955820c50d2098394d` |  |
| `tasks/instances/expected-2/T44.expected.json` | as in the study | `4e93b72cae0bb4f69456ff00f3c417f453a33e1d8dff16579bacb81864c8d6c0` |  |
| `tasks/instances/expected-2/T45.expected.json` | as in the study | `5890f3c00737e28afbdccccfbf8d7d1ce55c9270ffb11764fcfb18c525f5c298` |  |
| `tasks/instances/expected-2/T46.expected.json` | as in the study | `64a86611488ddcd8ae25a3f00559a230415922c3dfabcb14ae198fa710186e65` |  |
| `tasks/instances/expected-2/T47.expected.json` | as in the study | `f4a793bbb651b4ed39c4fb68eeef447d285fdcec0248e74aaaad785397bfe863` |  |
| `tasks/instances/expected-2/T48.expected.json` | as in the study | `ec6b60f5170f876a3b9c03c26cbea74b018ad68f1dac84e2888265d7cfca5409` |  |
| `tasks/instances/labels/T02.label.json` | as in the study | `5f6ec32bcb4c1d6f265ffaab0874ca4a38f2f981f6787f03376cd8bcc54660e4` |  |
| `tasks/instances/labels/T03.label.json` | as in the study | `6a07a1c837e28873882fc2b81eae7e6dd3980ce42bae63715416a64dc8a60ca5` |  |
| `tasks/instances/labels/T04.label.json` | as in the study | `cb1a79ac39138b7caac514d408c242d50099d12e1b93e6f4ae3951b046686c62` |  |
| `tasks/instances/labels/T07.label.json` | as in the study | `305044719ff1b935b62041c89ba23370ac1bd446128d9085394f9896320863ee` |  |
| `tasks/instances/labels/T09.label.json` | as in the study | `ca37bec539ecac62e48cd2dec6ea6a231207682f39a4697b8d2d1683d50f4a4c` |  |
| `tasks/instances/labels/T10.label.json` | as in the study | `87fd43468da3f775706d3620362f50cab3e306b075fdb6eb224d2a25747f1446` |  |
| `tasks/instances/labels/T17.label.json` | as in the study | `c0c3837b2610910d3e1253e8e27347a53ee89ed51b184bc690fc3d30005a23da` |  |
| `tasks/instances/labels/T18.label.json` | as in the study | `9edf73684cdca257ddf48b8adea8f412fb4ee823616fbe448f16ae36d85a0706` |  |
| `tasks/instances/labels/T19.label.json` | as in the study | `c175a301cb1a755ab406b52dd9f7e4dc5965c09a261baeb3b00342cadc917afd` |  |
| `tasks/instances/labels/T20.label.json` | as in the study | `e493ef1e4226cf40ef7a4603551ffb9225095bdf8942e732829e1d9cfe56ef3d` |  |
| `tasks/instances/labels/T23.label.json` | as in the study | `224ca81e7b77ba9296f3290af56596a068fef6f7631facdd352356a4e1a537fb` |  |
| `tasks/instances/labels/T26.label.json` | as in the study | `6df77231ed12cf1823cce9d8df41aad4e1d85d5302fb5ec735062edf425c8d2a` |  |
| `tasks/instances/labels/T27.label.json` | as in the study | `7eb9f448876bf2b327bf2ff8f787459d816364e185721c818e7bb810b96c4659` |  |
| `tasks/instances/labels/T31.label.json` | as in the study | `617a8de46f89aaa145cfbd07f2ae4d43e83546533b9319e16e18841cf29d9431` |  |
| `tasks/instances/labels/T33.label.json` | as in the study | `6232681a76ce667c2938c3f3213eafca5697d7d7cc1e54d2c9f7574696e43da9` |  |
| `tasks/instances/labels/T34.label.json` | as in the study | `5d31f743f50611dd027e5423441dcb0262a6a09b6ed59ed4d9a9f0e9a3b7ddb1` |  |
| `tasks/instances/labels/T40.label.json` | as in the study | `6afb06e4bf729d0779346a0418d9c102cdf868a7aff3984c96ffe156f76e34a2` |  |
| `tasks/instances/labels/T41.label.json` | as in the study | `b794fea95ff8d518fc82f4a198fe083d1bb50eaa3a173144831f45ab0f917422` |  |
| `tasks/instances/manifest.json` | as in the study | `21715245f376f3e7af83f081f715792e6aa79244cdd986b14c2f31fc3241a7a5` |  |
| `tasks/instances/sampling-log.json` | as in the study | `758982e96d13cc94322cee9606152df9a7d91f7de40a64f7e98a04125192a3a9` |  |
| `tasks/instances/supplements/T08.supplement.json` | as in the study | `aaf03db840dd73ff829f24113be6d348bfa530afe11763cdc44d4ac164ed475a` |  |
| `tasks/instances/supplements/T11.supplement.json` | as in the study | `3dd5198c2e5061c8e1f79a96914f65c62c018fd334e2eb7ddc1e1ce0359c2bc1` |  |
| `tasks/instances/supplements/T12.supplement.json` | as in the study | `a908213a46cdf66ff567d45ff04e53d963b7aaebb5db29afdcc0dc31f05c7070` |  |
| `tasks/instances/supplements/T14.supplement.json` | as in the study | `7de4ed031eccd87e30413a0968acc0bb458f79e886422db2a53dd6ec45d81d28` |  |
| `tasks/instances/supplements/T15.supplement.json` | as in the study | `49643d04c4a500437bdd0febe7c10088efd5f3b87687af792f9878a681747ea5` |  |
| `tasks/instances/supplements/T21.supplement.json` | as in the study | `049cd712955fbcfd08a71ac96e815d96e0567533aa5b9400d2aaab4ddef8a8c4` |  |
| `tasks/instances/supplements/T22.supplement.json` | as in the study | `8fab709f15b5d63bd4b76494b81c1243cf43d981f3481858664c3d32c684a9c9` |  |
| `tasks/instances/supplements/T28.supplement.json` | as in the study | `033d4d889cb113ae342bec057f95b7edd926a1c1644811e3ea7b4f68241dea30` |  |
| `tasks/instances/supplements/T30.supplement.json` | as in the study | `e25d40537abd4e9050f4fea09c9d03aae6f641977931e1f6f9b4f5e3dd760db7` |  |
| `tasks/instances/supplements/T35.supplement.json` | as in the study | `59a87775305c6e0c77b4a7cd6a595f750f851d7ecb8ca6ecc75022ca7db378f8` |  |
| `tasks/instances/supplements/T36.supplement.json` | as in the study | `0a330946cfafc763f3db4c4e7c5bb903795c7fee3dc7a33341f902503ae0ba96` |  |
| `tasks/instances/supplements/T37.supplement.json` | as in the study | `51577a92b1499469826a8ada618c85bc1232b39e893794fc426ef4aab7a47637` |  |
| `tasks/instances/supplements/T38.supplement.json` | as in the study | `557cb34a9d9672c9a1ff36a9c02c9269a7a13a4577ae96d05ac5e966f3263700` |  |
| `tasks/instances/supplements/T39.supplement.json` | as in the study | `3efcc3220060eba652f454a17cabb033862df07915e71814fb0d39f69337c1d8` |  |
| `tasks/instances/supplements/T43.supplement.json` | as in the study | `8c73608eac7ae02e20c5883b54401498b7050610b3a82e8f08f9d167ed43a7c5` |  |
| `tasks/instances/supplements/T47.supplement.json` | as in the study | `3f3992c16e7625ab35c2cf0e5fe99037afb75585336e095650b5eef5df0813fb` |  |
| `tasks/instances/task-files/T01.task.json` | as in the study | `4689c88377bac0867dc4e6ba1c222826ff04351a940350b6c5bf5cd1100dfa3c` |  |
| `tasks/instances/task-files/T02.task.json` | as in the study | `57eac8e59f4f55a892bbf528f904a57c95fe8acfc085786fab714c02da048bc4` |  |
| `tasks/instances/task-files/T03.task.json` | as in the study | `225bda359bdd13b2e54ca8d5a66be81326ada4f3c586609d6734d0182db346d8` |  |
| `tasks/instances/task-files/T04.task.json` | as in the study | `c16dc03f519227d781557ee69a7bd4bb870c1d76db901aa23fada6c1e42dc191` |  |
| `tasks/instances/task-files/T05.task.json` | as in the study | `c061d9b5bd90ec57651878507fcc23f7191fbe987499320580e221d2189a011b` |  |
| `tasks/instances/task-files/T06.task.json` | as in the study | `6512a3ecc7d5636ecb40d145193c913368a0426e195ba9ab47a4c9603ca8dc3a` |  |
| `tasks/instances/task-files/T07.task.json` | as in the study | `0d118ea691a6335b591b8cee685ef2ab9a58a7121c960a45fbaa4b61a0753ffd` |  |
| `tasks/instances/task-files/T08.task.json` | as in the study | `82551d1a0c4b34ba680d2119bd2ba959a091fe5d8c59e6078e9d7358a8ba9682` |  |
| `tasks/instances/task-files/T09.task.json` | as in the study | `fdd44791c7adb70e4eadb1a9d5fb869f5a607d125610bd660efb35088ce9556a` |  |
| `tasks/instances/task-files/T10.task.json` | as in the study | `1df07ca3f5aca164726bb775438c7be7c635a6de58c6bdbedcccf25b4c71f561` |  |
| `tasks/instances/task-files/T11.task.json` | as in the study | `5bb8c26de22f2c2772c066076da419c5cd25ace942dbceab3c22d37a3569b1cb` |  |
| `tasks/instances/task-files/T12.task.json` | as in the study | `d5b80c721d88ff859113a4c8e3f9a0fbc0746c3317736012b4c74b06c33e1990` |  |
| `tasks/instances/task-files/T13.task.json` | as in the study | `bd6b5cb1f65b2bc0ffb23e21f355c3f259492966aa961313964bee410aa85508` |  |
| `tasks/instances/task-files/T14.task.json` | as in the study | `401def175226eaee131622f591ed64cbe02883f5805d4de808789bcf59aa8144` |  |
| `tasks/instances/task-files/T15.task.json` | as in the study | `f7b47c077bb07fe54b00f2ac9acae308ab87525a8840e2509daf3a9a955ca7a4` |  |
| `tasks/instances/task-files/T16.task.json` | as in the study | `0fa478080941bd4407a8794a62577f631e9110e22a8364038f9f8f56323d017e` |  |
| `tasks/instances/task-files/T17.task.json` | as in the study | `ec4669f5498821d99cd96cf3c4dc8d33dbe999eb12636c68f1897e82f6539d38` |  |
| `tasks/instances/task-files/T18.task.json` | as in the study | `5fbb4eaf80385b8b051d1dd27a11b57c8be03cd6b2ccc3db75682d66bf5c5382` |  |
| `tasks/instances/task-files/T19.task.json` | as in the study | `5f3d602964f6a59e576df96c60263a05cc7463678515d9b9e60b7263b557800e` |  |
| `tasks/instances/task-files/T20.task.json` | as in the study | `21bb9dde09d25434b8f42fb638706f5d2ad29e002578193bef9ec814d4f172b9` |  |
| `tasks/instances/task-files/T21.task.json` | as in the study | `dce7bec46c6431ab28c61ec30808444cf2019c4d3f6dc81f05e9a1dc87937ab7` |  |
| `tasks/instances/task-files/T22.task.json` | as in the study | `a49def7095a76eb70cd1be5c11f72fbd73c7a300391ab8fb31b43b4bafc60112` |  |
| `tasks/instances/task-files/T23.task.json` | as in the study | `cedf1232a014c330a3178af567368e9be192f416f67b74233eb4205dcfd0ba3a` |  |
| `tasks/instances/task-files/T24.task.json` | as in the study | `d926b298e0dc761c55d3f16a9de04ec8b67fb8e73be95b9dbc2c6b0b64be480d` |  |
| `tasks/instances/task-files/T25.task.json` | as in the study | `d9c7931beb4c6c3a86c016763887c65a65a66e0a595ad60093374364f8c3766e` |  |
| `tasks/instances/task-files/T26.task.json` | as in the study | `4eee21b6e0bbeb781e7fae569cb9da02cadf94338dd982ac95b504d3d6614813` |  |
| `tasks/instances/task-files/T27.task.json` | as in the study | `dbf99d7d51fd6b3b957ca77bb81b56dbc75b71c592d38d6c21cca132babefd5a` |  |
| `tasks/instances/task-files/T28.task.json` | as in the study | `ce78c4cffb80ba44fff945672902683635690495bc43646e9c29934bb0f64121` |  |
| `tasks/instances/task-files/T29.task.json` | as in the study | `0ed1e0c0e1f04405458d59cbc98bc67169ae564aaaf52384dfb5f08c556b37d2` |  |
| `tasks/instances/task-files/T30.task.json` | as in the study | `e5679f145c4a7a032f3b3234155ee3882510a40772e07a52c4838bba966a6162` |  |
| `tasks/instances/task-files/T31.task.json` | as in the study | `d0005098ad908c2c25722ab3378d32637aa732f1ae09f8fc28433411d3ef178a` |  |
| `tasks/instances/task-files/T32.task.json` | as in the study | `b3aea9d6267b214aafaa0a3cfd31b4a5ad4a461c1c90d4d7e0f041982b2c5a5c` |  |
| `tasks/instances/task-files/T33.task.json` | as in the study | `a084b5331a6a2d8dcbeaf08843ba164404cf990b758b554a9786b24968501c2e` |  |
| `tasks/instances/task-files/T34.task.json` | as in the study | `c202a992d92ec5a7984407a1ea2cced90339c423ac4a7c86803be92141e81a7f` |  |
| `tasks/instances/task-files/T35.task.json` | as in the study | `5021b4e87bf851214fafb4a9ea09fc1e0f3bb18d6ba3d79318b0d24eb29a05f6` |  |
| `tasks/instances/task-files/T36.task.json` | as in the study | `47c46f4f4bb56dab7a7929a9b984cc42b4aad834d528497030c74696300a24af` |  |
| `tasks/instances/task-files/T37.task.json` | as in the study | `1d5a2810c79f8adee1353cfab7248d4d39c944f798b5fdd524b1bde78403d311` |  |
| `tasks/instances/task-files/T38.task.json` | as in the study | `851a48c5e885bea09ca66b1baf724f29f4406db15fc530462c48f5c16ca51397` |  |
| `tasks/instances/task-files/T39.task.json` | as in the study | `6523071b2e8a09acf05b51090957c062b0c893cabddcf357f529de3efd38b470` |  |
| `tasks/instances/task-files/T40.task.json` | as in the study | `548c7f7846e568cd2f1930bdc66817b2d0546a6bc063ed192d8ad2954d2da6db` |  |
| `tasks/instances/task-files/T41.task.json` | as in the study | `9ef44d78379dda079682832d3fc313cdb5bd4f09935b9f685bfd9431599dd2a0` |  |
| `tasks/instances/task-files/T42.task.json` | as in the study | `2fc0dfc88d5eec3edb0cb370ea7d61a77ec8ecc82cd5a59cf12911768390426e` |  |
| `tasks/instances/task-files/T43.task.json` | as in the study | `e4c0cecec16484bc23f948096038d5edc0240520ff7f9709c3f5c27334c93565` |  |
| `tasks/instances/task-files/T44.task.json` | as in the study | `e1808b2ceec749a973a9f2a3edf78a91163f9e4d9a6e1613b137d3398c970dd4` |  |
| `tasks/instances/task-files/T45.task.json` | as in the study | `14c31a330974790b6cf117aedae59ca276c9209b6a3ca63261cff208a0403918` |  |
| `tasks/instances/task-files/T46.task.json` | as in the study | `6761de4c6e5644ce9560feb311486a97a87d2c78030ceb8829c47d0aac3d6c78` |  |
| `tasks/instances/task-files/T47.task.json` | as in the study | `85b6e46e25094cf1cffa9adfdafba5362245b4de04353b08bbbf312c5c85f4ca` |  |
| `tasks/instances/task-files/T48.task.json` | as in the study | `a8fcd8e37e2d7aaaef190d68abce06c520cef11362addecca84116e776b98f2e` |  |
| `tasks/seed.json` | as in the study | `e82fe791a964598c665562d39907200d4a91f0c31bf71de0d84f313c9182a59e` |  |
| `tests/test_adapters.py` | as in the study | `711b2c4b22fc60367fb008a48e7d7486d36ddf74c06b69e6f53aacdb97ef6648` |  |
| `tests/test_mpet_clothing.py` | as in the study | `233e5b19a4b82f8a1deddf8979583998d36bc46e5eac3cb06745d99ae0179895` |  |
| `tests/test_utci_humidity.py` | as in the study | `3ee2b5c5fcc5133ab5b37a68d04b53dfe4c6ecee7c0032a32ef9db4a0edc6931` |  |
| `levels/build_levels.py` | comments edited | `8b21cc1af2fc5fe111b7e91aeebba4ff6d62abe65b58fca33fbf1c79fccf7210` | `53cce951196903723ecf0a872dd21b4ca320932ffd6375d6256a61177dcdf63d` |
| `levels/build_sandbox.py` | comments edited | `47b8e80a81ecea36f14eeb62164474e7da168085ccf3d4e050112fea18a7b4fa` | `4e80abd6d5ae9cec8abcd597ec60d0c3dfec1e375498239306628a46ea067961` |
| `scoring/__init__.py` | comments edited | `96fcc0a07bdd42cb1067641468a8af42e828fb4c60b9d909d6a46a44509cb8fa` | `89b43b2c9698dbd4be8832bbc0aa746587c572cf844b07e167d040caf925d169` |
| `scoring/delivered.py` | comments edited | `66e40da00d3b167efbef8d64fff1e37b1326ddf70e0ede3cf3996b038b0c845d` | `6f2c251d327076bdd5eb915a002b6aaf9c96edc70dbbcafc67a419c3c7d1d491` |
| `scoring/extract.py` | comments edited | `bfcc05efbc6f3abd65efeebf108eeb67e0b8d6a3cc11883d85253967fe3e3b3c` | `4c3bc30f75b9464bd65dafb540bdeb52c8f842da82766054eac096c5b7ed9f2e` |
| `scoring/judge.py` | comments edited | `9ef1f15894174b85248ca07e70156f3da2f6edef70e1e111f88371960f470554` | `e1946ecde01ca24553d4b84ad1c96e8662310fd237edb665331eb9bcdc0db8e6` |
| `scoring/numeric.py` | comments edited | `55f2a06a865ac0e6345db77efdb84648be552c9f4d50b54a81bcd90b64a50af2` | `6431c4f6eab42d8f3bcef7a44fe9acb2142dd763eeffa51aeb81391b168aadb1` |
| `scoring/text.py` | comments edited | `706324cc8b380039a23dda93dc9c9ab03d54f799fd1cdf3adca9061850bb5a25` | `86ad329c7ed26d1db593e73f25d9e7a98a3c0a238efa03ed41eb98b42f2a11be` |
| `tasks/applicability.py` | comments edited | `bb51ac04b8a50fb2f5f6202a4fb6efe658f6cf7568b54be5fa4d7aaea09ccd74` | `a53cac0872f14f0ed18a5e98f81da67b9ba0ff31c1f4d6fdde39bf75fdc6a260` |
| `tasks/compare.py` | comments edited | `54fc3de351b557d4aaa3dd7a318d0cd6bfcc572abd5704744fd6db17b7dbaddf` | `e22e0e9d337a5a1586a56215736f78cb4a1a3e1707caf73ace7770a419da58bc` |
| `tasks/draws.py` | comments edited | `b25f2c148445cf10d404f860114f5befa5babe22f65c4f3fd008077162fe38a9` | `3e125bd93e4fe47626f0861a8a706e6c71d4275639308adf4cccf9952345c6be` |
| `tasks/expected.py` | comments edited | `4822e3a108f298cf3011965fb9efe1c8a6086064943fa5a8774b04e4c35b9bb9` | `f5f15c790fde910ebc5e264337a4ec3756dc380baea26717b7e8977b0fab0882` |
| `tasks/grid.py` | comments edited | `23538298af0940f79d90dfa0dc5298a3cebbcb300c9973c86e8c46eb0516d954` | `963a523c7cc840eebe9e05f6c68893bced1f10a27b0838bf474d4f2573b56c36` |
| `tasks/independent.py` | comments edited | `fda683aa1c9384df8639211226f4e7b99befd8c54dd6b46657f4349ba9dde8c9` | `cac5afe89ea54d13b4ab21f25ba599183e20c20654cc55e3b5024e5cede6156b` |
| `tasks/replies.py` | comments edited | `5221bb0092dd60d94a079dc1e706b8ede22b9f1ccfd42c281263f7a154f2efb1` | `6694fa0e3d34783462fafc142a86f0d9f47c150ea28ff6ad763cc6646c6ad434` |
| `tasks/seal.py` | comments edited | `a951faadb11c239cae2648315811c226c899d5ad1ed6593869a025ddade46225` | `b065acd9055b7ee24a5500a754cce0ff6c8f7200da7526280eb1aa449168b010` |
| `tasks/slots.py` | comments edited | `171e7cbbe692433c0558a0faa35d1d425b1a6c0667646e8e3ff544ab3c1427d4` | `1dc4634d6ddc742afe7190b307a3c8aa96b6853461d1f3a2933e2d904ab9dfaa` |
| `tests/helpers.py` | comments edited | `2c22cddbdd804215ae896600f3912bada6616835c8f88a31ffed7b6dba9d732b` | `d11993c0f93181cbf4f3b369f9b550d02b70bb0f04d75b24f729e3da9a9b35fa` |
| `tests/test_adapter_swap.py` | comments edited | `38b6cdf1b885a7250ce14218face50022135e523da0773fa4e8776197de744c8` | `df17b5255098c680ca158a7683f9b8af200721ee0d16fe9c74f917db29b06df5` |
| `tests/test_instrument_range.py` | comments edited | `c218acc6c98b63c0b8875e2d4c3c4f4abe6eb2df04cc6d8233c4e933330ddab0` | `bb5bf9d934c38be49e5b7ddf9a6272179e7edf90a1da3e856ddba2a26f93aaff` |
| `tests/test_pipeline_consistency.py` | comments edited | `b8b9c16f9daa666e5369330c9c9c46e4ebb50194df1046c4a2a175e6f36e4300` | `854acb26a8856861516cf35fdd6783f1f359f1c3104e8cc9c17e7509baf39cfd` |
| `tests/test_provenance_chain.py` | comments edited | `4f7875c193724401aba66a3e0b632c4e7552e770acfbcc01a74a8133e10d80d4` | `210e3575fd9deec81f86da22259668070958776e709ac91c55a914909343c701` |
| `tests/test_r_pipeline.py` | comments edited | `8738b6e850957b17852b557ce84916747b0b1947d1bf7db4247eabb514d81d0a` | `f9d54a45eb28ff7865b13412b0d3eac58645d10bf18328c93a685d4acd781ed8` |
| `tests/test_recomputation.py` | comments edited | `bf4ace24aaad2af71f784365c6950801579b2c60668823507c390b387e1f24df` | `ab809f41effec3dd76f3e7225e40cdf4a2418d00f886842b73a9a142fbc8d183` |
| `tests/test_reference_conditions.py` | comments edited | `66a5e399412ce037f6c09f880a0935848e3fe55af95a39bb4095ba9d7c66f8e1` | `de6dedb1a7825299c3464d1c9b7a44895b91aa8cb4ae3d14918d9667337d57ee` |
| `tests/test_report.py` | comments edited | `0bf5563d0432f6e46ffcc31d76730044c57a6f8e70a34992515f28a44e8c18fe` | `02675d966bc106bb287684efff7e5489118b85c483b6dd438c70664f13ee8a22` |
| `tests/test_skill_scripts.py` | comments edited | `9857560d17ddb0ede7da5f589cee631cffde8161181cfa5601182c475d0246e8` | `d7d313737ab3a2633caa88e3fde863fb40d6c4604775817d5ea1a79482759deb` |
| `tests/test_units.py` | comments edited | `5198eb5f6d438a2f5c37ab52a5b33052ef4758df8ea108535742cce0b0ec3bff` | `32b58abfbe4c0e33d0b993303ec8c10df2684b57ed6a59128074117995696262` |
| `tests/test_utci_range.py` | comments edited | `b4fed85b6e57cd4e9a759057212b69ee5aeca6956c165263b7201931b8a6865d` | `1174931eb0c1c5779a308d105b75fbc5e18382184e21b4a15efda236175392b7` |
| `tests/test_validation_interception.py` | comments edited | `86b6e58f6416cdbcdc423282dfa7b91a0ff44f97430b2a4e92d88585f9d19a55` | `991a57912dacfa98ab56eb7513e833df5895c24ec4208b8cf3eb196b3f54997e` |
| `tests/test_weather_prep.py` | comments edited | `177fae81f82449039bdec9c799e03cf178a992e26dae483b3836c0e5208e9956` | `71e7e28d3538efe4066cc904153dc7e965f872c15fe3b7f4a7fcc8f7e26fed47` |
| `r_pipeline/README.md` | text edited | `9911111fa3f33dfdbd33de5bbe87b08c1da036c92d490d1578cdf9bf1cf9ac2a` | `39dce88b59dee13693b7802608d371eecea619ac1407d76a20d2e2594e473fd9` |
| `scoring/r_runs.py` | internal notes taken out | `2ad5a9e63ba598dd4179df77d21d7053aee845f7487d8f3da82ad3443e0fd026` | `a622aeb9845e5047f7e9fb7db6ba8ae62a3ae98eca1d4aad397bb6b7a6e024b3` |
| `tasks/amend_expected.py` | internal notes taken out | `168428028f631bf0e3f08b92d3e0a1d696238e76547ead32291f25ebc2e0727a` | `51f0ee1642153b6a40ed9fca8aa913f450783c3e62237477070bde3316b90276` |
| `tasks/generate.py` | internal notes taken out | `7c179f02b2d1f9ea146d23f6327d1cc7d12d2bc9aa71cba1b9be03ff45c12697` | `8b6d40bfdbbea9407f3599e6d0c82632ee414f4563d4853546209b2895e54459` |
| `tasks/grid-levels.json` | internal notes taken out | `750548ab3ad2e7af6a24a06938f2ae3bb40f1d87646ad313cc352ee45a43afa4` | `f94029b511a2f31cc7d27ef064fded660a83e084ca5aeee905db9fac6056815b` |
| `tasks/instances/expected-2/manifest.json` | internal notes taken out | `1a7aa5d7c6eb7fb79f90be87f12fdb287ef0db5f46e51beaf4faab55df402595` | `c8075e92ee86d4e26bef6bac32a8dd6e4f5ec5a378df4cc3de4e7d478dbb9357` |
| `tasks/instances/labels/T01.label.json` | internal notes taken out | `5073d9ae4e22ba5bc309368498173c057157ce80c6571a6c9bc45b05dee6bd37` | `aae6eb3699901a31ae299c81e3a0dc607fd882857388cbca3a701e10b72162ff` |
| `tasks/instances/labels/T05.label.json` | internal notes taken out | `e44ac76984c66d665a60d076945b99b9e08cf9d0dc6d0fb3bbba1317a3067590` | `783bd7106d20016b6b0dc250dceb6d5facd476d3a6db0cb3ab1e44b13e9b75a6` |
| `tasks/instances/labels/T06.label.json` | internal notes taken out | `56016d4aa1ac6abcb44cfd24b4c58878242e9604ae8090fe7e212bc984187b37` | `10cc84a68abbc32cdb40a63646ec818e8f80912b5ad4115af241cb51b4bc9b0c` |
| `tasks/instances/labels/T08.label.json` | internal notes taken out | `d84fd9f41037c4a8467c2763d51e91d85e186703d1d3a3ea1435e12dd850e4b2` | `26503651a94e5a6c9444f208231ae581fdc110c9535d3cb0d071f42d782ed6bb` |
| `tasks/instances/labels/T11.label.json` | internal notes taken out | `57c34648bab1db4288a6def96399f647a0fed62c4e342eb286378b63cd9895e4` | `13bea20e402d91c6701a4d52755a92fa1eb407f4ada0c45055555d9f6fb358a6` |
| `tasks/instances/labels/T12.label.json` | internal notes taken out | `c0c73dc83cf87bd630d6e4de3b084664eec8f8bdda87419c9ad0c24f46244cff` | `28d22326c27ab9e29bcbd27dae94ee9d491b6693db3d87ae0edf7e65b9accdae` |
| `tasks/instances/labels/T13.label.json` | internal notes taken out | `d7d7a935933112d7d66ff61fd4614f04008999c89de9d3f444fab8fd107a7c95` | `e49a90c354c9c7f523c07876c3af004f6026fecc16f1026c247a42c38bd595cf` |
| `tasks/instances/labels/T14.label.json` | internal notes taken out | `e4c1eb68a6fa97c53e6e9d22d1c5d52182386cddeb9049a69c6be6821d397a69` | `23157d669429b2e7877f3452d23a02995a2f67849ab5735167e37c16ebcbe289` |
| `tasks/instances/labels/T15.label.json` | internal notes taken out | `a4d7c7cb0c6e2486d0e18ff45653ed30df5402ab36ac50a4f0d38a8d5b570540` | `85e6bd28ca47e680ba095ce324324a4dcd6016fbb13a546db00eaf15aabab4f3` |
| `tasks/instances/labels/T16.label.json` | internal notes taken out | `80406d0b4fccd42411749f301406d21ea58a8f61b0af17bdb22f32c8a7f3aa4b` | `1313bf29ed4a6c80ca3d0a702ee5f9d4740430f29994baeb183ad479ccf574d1` |
| `tasks/instances/labels/T21.label.json` | internal notes taken out | `3377a5c690666b3aa90a90d8dc079b050542ba9059708d589d267f686445e2d9` | `af0dfa529512f620946621e07788bced7136ed7cde13c3927f3e0a2f469037c3` |
| `tasks/instances/labels/T22.label.json` | internal notes taken out | `69ba42969657bb223ce7e956f7052cd4940fd6652f0275b9e5755821ede876ae` | `4453d51fdf09af15005ea74f04d973b38eb3d594a25c0ed628e080dabede5e1b` |
| `tasks/instances/labels/T24.label.json` | internal notes taken out | `b589e62a04036e1ac942d2a854cd62269afa7f44cfcd4dd8f137d5ff0406ade9` | `3fcf18eee27fdddee752c85a8e5f18c602d8a736bbf5a616362ef08938faffed` |
| `tasks/instances/labels/T25.label.json` | internal notes taken out | `14ccd97bf4434aa115fe75a016543e2d577f6b27de7de6a5d388a99ae4c81d2d` | `c43f162be6838b463108c60383ba588f1fe1e791926486004fdb7942046d7fe9` |
| `tasks/instances/labels/T28.label.json` | internal notes taken out | `edcd16298303092a4e589b302a3ea50024484aad92b3dd6447f2f98bfaa75652` | `9e42fe7b858039333ced31d1db1d04f22b251e04960afa5d39771a01ca88bb5c` |
| `tasks/instances/labels/T29.label.json` | internal notes taken out | `9c1963dc2602756571f58cfeaedb7c21a6f5c529968ff4bd225ed30e70486828` | `a4d79f831222b393ed9b060dc8c2b56f2b78afda1fd0602f55397df00fef3bf1` |
| `tasks/instances/labels/T30.label.json` | internal notes taken out | `9c2ab2e01b189de89a99a007b65d4414076cf551cc0d7cce9af8044d471d1f5a` | `08148aa3b236c2e848786b061ab99ba480f3a8d4b415a41a78d21b5bce1db9be` |
| `tasks/instances/labels/T32.label.json` | internal notes taken out | `9dc75525ae2fafbc54f0d0ffac4a944a77d35e5ef8b36cc86b0a76d5ab71bca7` | `880c3250f509342013a8b226724753798981d5875029455b1fed9a472cf0f361` |
| `tasks/instances/labels/T35.label.json` | internal notes taken out | `b6e6e5f5560506d6fac2ceaedafcc15ccc3a651561c57369bfaf985ef05f609b` | `656d69611c82559aba3abb380eeacb00a31640f283a1a019531f8cbd4d37944d` |
| `tasks/instances/labels/T36.label.json` | internal notes taken out | `dfb08cff75e714a3d0596a2e37514c4c8da43ece5c005d303625bbf13fbc6e83` | `1764d0a668353f7f9f7dfb52d4b05a3c7636e40b67644e59332589c03876a71e` |
| `tasks/instances/labels/T37.label.json` | internal notes taken out | `d350ab72798b306801f82b9a5598f1b226498f4a2e55efe3837b4c139c8ad272` | `5cc9c15fae94cb6245f19401188c103a339debffbeda408c3184557c5bad06c5` |
| `tasks/instances/labels/T38.label.json` | internal notes taken out | `ffb7ef651ab84bdcafb8079f3e4cb542d96834339d677d71aa0b6717e97a7d40` | `912966e1e61ad8ae88b1d55016c975fc46631ecc5028411ce0f3aefd9b9f503d` |
| `tasks/instances/labels/T39.label.json` | internal notes taken out | `1f5e10f4c969b52fab3b73db77b1623fa4989148c56289642d0490891b81d167` | `6d7643230436b37b9b4a3029e0510c6447f96ab1e5adc5bfac33559d7b61dd94` |
| `tasks/instances/labels/T42.label.json` | internal notes taken out | `7f3798bd2cc4a834dd5b41940a883c1a394192770effe8aadbfdf28f044fdfff` | `b9a942a6dd8d29a6f489c47b5d6b4fb5dfa70ee6fe92c593292b97a9fb89eb86` |
| `tasks/instances/labels/T43.label.json` | internal notes taken out | `d81c73ce071f4b814b17208c6086137901f971894d1f64771ff3e92f9806059c` | `cc23d1595b5332c74f47df29825bf035616741b0733e3e35ebeb9bd21ae03a0c` |
| `tasks/instances/labels/T44.label.json` | internal notes taken out | `f604a91c722b287e9ff6919532f1b0bfd41460bff9894486adfd8dc509a35372` | `af0ff432ffbdcaa80c6fde9146114951c50dd0e7bbb6307aed4b509a61865486` |
| `tasks/instances/labels/T45.label.json` | internal notes taken out | `5a191b3c8c1268e77b965f1417648bcfb2f844b2a3334d2cb5679900743dafca` | `4461d5daeae938027dd420454b1971ddc8bf25302e8b88ddfd77f879c76cae20` |
| `tasks/instances/labels/T46.label.json` | internal notes taken out | `5854eb6dc0cb356dc43af9cb187c2dccdcd7895acf06df873c47fa3ce7a9fd4b` | `ad705099953d1e3f64222a4f6f3868b5402444129c74ae2c53e9f6cfda64f095` |
| `tasks/instances/labels/T47.label.json` | internal notes taken out | `78d78fc0a97933975e5bc9c7f8bc4d101c72506283fec33755b2287f65909dee` | `d7a4f2b397285d6bb8f57a77fb62c1869d55e81ad4c4ea722c82640ce0adb30b` |
| `tasks/instances/labels/T48.label.json` | internal notes taken out | `6da02201619f3541411d0006be00a6bf70028e67c29a08d25be6798e6d7cf279` | `1f98d5c9699dbfdc9155adc26f139af58b12283831f52445fbe6071b3a699d49` |
| `tasks/operators.py` | internal notes taken out | `c476eb05d668d8a3641022f56168a5e128ec5e2b42bd94a080c23e5e3de3a2d5` | `4765088bc6b289647f27e11d7cd11c7ca7ccbea87556741a3490672a6e026367` |
| `tests/test_entry_files.py` | internal notes taken out | `d8e974bb7ca2b207fb95e691a51d14a2b39245230072cbd614871d46077a478a` | `8265adc8c9c4e91d131cc42eaedf0547d16f24fed7ec9cbdd45f7358f9ad3abd` |
| `tests/test_levels.py` | internal notes taken out | `76a7fe35a9eda3bde70bbdc2427a60191c7c2408a9cf818637e9bf8f51956426` | `8c01297e6c45f4ce0ac1d7847eb480e140733a11e4148d2f69337452408ed300` |
| `tests/test_reference_frames.py` | internal notes taken out | `6fb0b65a48c649643aa0acd6dd0cdd087e95f0d5f52fd158095cccbb74661198` | `0596abc9ba6a926b9c8eca6f594c1f4050b32f6b117daf90429db34c2349897a` |
| `tests/test_validate_report.py` | internal notes taken out | `3976d6831ca7c3f26ff618347b3042a92a6494a6e1f3e0b57be0b7d157cd92b2` | `b8ac61d3522712d7273a4d72e8ec2c327824d2038be5172be8ba7b922b9bc18a` |
| `tests/test_wind_frames.py` | internal notes taken out | `e6cf61f52e789f516eeb381ddbd40be3d5be7093ae236c0038e8b1e550a126ed` | `c6c3a04160f956d885024be55e74669d78c01d34e2dcf0a886ad2f1dd708aa59` |
| `.gitignore` | written for this release | `787880a208ac63465354764015b15bd15a96949d4b08245f1e16b271a8f5c040` |  |
| `CHANGELOG.md` | written for this release | `4a9ee492487c1630bcb1def5911bc3696a5ff999955586840ae12a5f63f0a44e` |  |
| `CITATION.cff` | written for this release | `f6d131918b9949bc79eca19a657cf2ca58f8b4c2f42c63eb638f7adcf53d1d74` |  |
| `README.md` | written for this release | `cd970c5b4644a1ae984ecb65eda7154768059c9395a6aa0ffd0f19f2d579760d` |  |
| `THIRD-PARTY-NOTICES.md` | written for this release | `64a636e75c2821be8b2c1c8e47f560533aeb12a789573bdd2c3a8c9be262ef3f` |  |
| `docs/checker-components.md` | written for this release | `8f565fefcb4f955bdf0e5e820974d315fec9c65776f9d0a8f4cd26efb18f012d` |  |
| `docs/fixed-script-pipeline.md` | written for this release | `1fd05e5dc86c9af46dd3e3399a7c905079e17e9fea0c2e07ffdb5773312f81bd` |  |
| `docs/requirements-table.md` | written for this release | `1c80e6a2a6ac3d82b3685b5f161100511a1e5745f6e352a2c1ed982e95658f7d` |  |
| `levels/README.md` | written for this release | `fa31f8ff751859c1d7504b11308bd6945b98e062cd33136b8deafb89adefc29d` |  |
| `scoring/README.md` | written for this release | `8b57c861692f46587dbbf909895b2767af9864c6c8480b1b611632393af6c76d` |  |
| `tasks/README.md` | written for this release | `8b1eae7306ae80002e8febb92e1f50c4c8a92a27161fa6eaeb7246f75bac9dab` |  |
| `tasks/tasks-overview.md` | generated for this release | `ce4e521354e3d0ce2c5e6e3d0b5c17503e0230cbd21b9a6f10d722355716a476` |  |
| `MANIFEST.md` | generated for this release | (this file; it cannot list its own hash) | |

## What was taken out of the files marked "internal notes taken out"

| File or folder | Files | What was taken out |
|---|---|---|
| `tasks/instances/labels/` | 30 | the field `restates` of each operator, a note on the internal source of the operator. No program read the field. |
| `tasks/grid-levels.json` | 1 | the entries that named the project, the folder, the tag and the two data files the levels were taken from, with the hashes of those files (`source.project`, `source.handoff`, `source.tag`, `source.file`, `source.sha256`, `beyond_utci_range.wind_file`, `beyond_utci_range.wind_sha256`), and the name of a column of those data in the entry `source.window`. The levels and every other entry are unchanged. |
| `tasks/instances/expected-2/manifest.json` | 1 | the entry `replaces_for_scoring`, which named another folder of the working repository. |
| `scoring/r_runs.py` | 1 | the name of a folder of the working repository as the value of the field `area` of a result of the fixed-script pipeline (the value is now `R`). No rule reads the field. Comments and docstrings of this program were edited as well. |
| `tasks/amend_expected.py` | 1 | the entry `replaces_for_scoring` in the manifest that the program writes. Comments and docstrings of this program were edited as well. |
| `tasks/generate.py` | 1 | the entry `restates` in what the generator writes into a label; and in one error message a reference to an internal work item and a sentence addressed to the study team (the message now says that no cell of the grid is eligible and that nothing was written). Comments and docstrings of this program were edited as well. |
| `tasks/operators.py` | 1 | the field `restates` of an operator and its value in each of the 14 operators (a note on the internal source of the operator), and a table of cases of earlier work that were not made into operators. No program read either. Comments and docstrings of this program were edited as well. |
| `tests/test_entry_files.py` | 1 | one code of the earlier study in a list of phrases that the instruction file must not contain, and the word "old" in one message of a test. Comments and docstrings of this program were edited as well. |
| `tests/test_levels.py` | 1 | three names of folders that are not part of this archive, in two lists of names that must not occur in the folder of an agent (the test still requires the folder to hold exactly the listed top-level names); and the name of one test, which said that every level contains the one below (now `test_d1_d2_d3_each_begin_with_the_level_below`). Comments and docstrings of this program were edited as well. |
| `tests/test_reference_frames.py` | 1 | a version number at the end of the name of one test. Comments and docstrings of this program were edited as well. |
| `tests/test_validate_report.py` | 1 | one test, which read report files of release 0.2.9 that are not part of this archive, and the constant that named their folder. Comments and docstrings of this program were edited as well. |
| `tests/test_wind_frames.py` | 1 | words on an earlier version in the name of one test and of one local variable; both were renamed. Comments and docstrings of this program were edited as well. |
