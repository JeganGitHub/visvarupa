# Caraka Saṃhitā

Follow the transmission of Ayurveda and the Caraka Saṃhitā’s account of the person, mind and faculties of experience.

## Source and licence

The Sanskrit root text is attributed to Agniveśa, revised by Caraka and supplemented by Dṛḍhabala. The edition is the Trikamji edition edited by Yādavaśarman Trivikramātmaja Ācārya, as identified in the SARIT TEI header. SARIT credits Tsutomu Yamashita, Yasutaka Muroya, Yukio Yamanaka and Madhu K. P. for the machine-readable edition and Dominik Wujastyk for TEI encoding. The source and the derived readings retain CC BY-SA 3.0 Unported. [Pinned SARIT XML](https://github.com/sarit/SARIT-corpus/blob/1b819c4763a20e0270aba3d0e7f3cae55b37cee6/carakasamhita.xml) · [Licence](https://creativecommons.org/licenses/by-sa/3.0/)

The importer verifies the original XML digest `9f8c1730ff16265b909236539eebcfaa6ddb365fb67c0e07ff4d406b1b583c71`. The manifest records the normalized TSV digest. The reader displays the original-language text in Roman transliteration and deterministic Devanāgarī.

## Coverage and numbering

The index contains 9,537 numbered prose and verse passages in 120 chapters across all eight sthānas. The two subdivided Cikitsāsthāna chapters have four source pādas each, producing 126 reader units. Loci use `cs:sthāna.adhyāya.pāda.passage`. Ordinary chapters use `1` in the pāda slot.

The importer joins explicitly grouped line and prose segments, separates the TEI apparatus, and uses the edition’s lemma where it encodes a variant. Twenty structurally exceptional labels and 1,053 unnumbered blocks await collation. The edition inventory records their scope. [Edition inventory](edition-inventory.json)

## Graph

Contextual extraction covers the first workqueue windows of Sūtrasthāna 1 and Śārīrasthāna 1. The graph retains context-checked lexical mentions alongside the gated claims. Bridges for Indra, Nārada, Vasiṣṭha and Himavat cite the opening assembly and transmission. Comparisons for Puruṣa, Manas, Ātman, Prāṇa, Sattva, Rajas and Tamas remain in review. The rest of the text has reading coverage, with further contextual extraction pending.

## Reproduce the source

```powershell
$env:PYTHONUTF8 = "1"
uv run python pipeline/scripts/prepare_caraka.py
uv run visvarupa validate packs/charaka
uv run visvarupa validate bridges
```

The script recreates the TSV used by `new-text`. After a refresh, run the same script with `--curate-mentions` to reapply the evidence filter to the generated lexical layer.
