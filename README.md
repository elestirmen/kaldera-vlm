# Detecting volcanic vents and calderas in terrain images with a vision-language model

Code, prompts, protocols, raw model responses and results for the study "Detecting volcanic vents and calderas in terrain images with a vision-language model: a regional survey of Cappadocia, Türkiye, and a global caldera benchmark" by Ahmet Ertuğrul Arık (Cappadocia University, [ORCID 0000-0002-7952-4311](https://orcid.org/0000-0002-7952-4311)). The manuscript has not been published yet.

The study asks how reliably a general-purpose vision-language model (Claude Opus 5.6, `claude-opus-5-6`) recognises volcanic landforms in terrain images that carry no place names or coordinates. File names, code comments and protocols are in Turkish; the tables below give their meaning.

## Experiments

All 2011 calls were made on 22 December 2026. Each folder in `v2/sonuc` holds one JSON file per call in `yanit/` (raw responses), the batch log (`defter.json`), the scores (`puan.csv`) and the summary (`ozet.csv`), where applicable.

| Experiment | Folder in `v2/sonuc` | Protocol | Lock file | Calls |
|---|---|---|---|---|
| Caldera versus terrain, first round | `opus` | `PROTOKOL.md` | `kilit.json` | 365 |
| Transformed views | `opus_kimliksiz` | `PROTOKOL.md` (addendum 4) | `kilit.json` | 618 |
| Replication | `opus_yineleme` | `PROTOKOL_YINELEME.md` | `kilit_yineleme.json` | 234 |
| Older calderas versus older volcanoes | `opus_eski` | `PROTOKOL_ESKI.md` | `kilit_eski.json` | 384 |
| Regional survey of Cappadocia | `opus_volkan` | `PROTOKOL_VOLKAN.md` | `kilit_volkan.json` | 400 |
| Trial windows outside the survey area | `opus_volkan_deneme` | `PROTOKOL_VOLKAN.md` | - | 10 |

The lock files hold SHA-256 hashes recorded before the first submission of each experiment (for the regional survey, after the trial windows). No external preregistration service was used. The first entries for `PROTOKOL.md` in `kilit.json` refer to earlier versions of that text, of which only the hashes were kept; the addendum on transformed views was written later. The hashes of the submitted images cannot be checked here because the images are not included.

## Main files

| File | Content |
|---|---|
| `supplementary/Supplementary_Tables_S1_S5.xlsx` | Supplementary Tables S1 to S5 of the manuscript |
| `v2/kod/opus.py`, `opus_kimliksiz.py`, `opus_yineleme.py`, `opus_eski.py`, `opus_volkan.py` | Prompts, response schemas and submission of the calls |
| `v2/kod/analiz_*.py` | Prespecified analyses (`analiz_sayisal.py`: numerical baselines) |
| `v2/kod/duyarlilik.py`, `hakem_duzeltme.py`, `hakem2.py`, `volkan_s1.py`, `karo_siniri.py`, `maar_kiyas.py` | Post hoc analyses |
| `v2/kod/makale_tablo.py`, `makale_sekil.py`, `ek_tablo.py` | Tables, figures (`--en` for English) and supplementary tables |
| `v2/sonuc/sahalar.json`, `yineleme_saha.json`, `eski_saha.json` | Sites and matched controls |
| `v2/sonuc/pencereler.json`, `kimliksiz.json`, `yineleme_pencere.json`, `eski_pencere.json`, `volkan_pencere.json` | Window definitions: centre, width, rotation and mirroring |
| `v2/sonuc/yineleme_yasli.csv`, `eski_yanardag.csv` | Older calderas and older volcanoes compiled for the study, with sources and decisions |
| `v2/sonuc/volkan_kayit.csv` | Vents digitised from the map of Uslular et al. (2021) |
| `v2/sonuc/opus_volkan/isaret.csv` | Predictions of the regional survey |
| `v2/sonuc/hakem2/kayit.csv`, `tur.csv` | Corrected inventory with matching outcomes; confusion table of vent types |

Frequent words: *saha* site, *pencere* window, *puan* score, *isaret* prediction, *kayit* inventory, *yanit* response, *kilit* lock, *cift* pair, *ozet* summary, *tanima* place recognition, *kimliksiz* transformed view, *eski* / *yasli* older, *yineleme* replication, *koni* scoria cone, *dom* lava dome.

## Reproducing the results

```
pip install -r requirements.txt
python -X utf8 v2/kod/analiz_opus.py
python -X utf8 v2/kod/analiz_kimliksiz.py
python -X utf8 v2/kod/analiz_yineleme.py
python -X utf8 v2/kod/analiz_eski.py
python -X utf8 v2/kod/duyarlilik.py
python -X utf8 v2/kod/ek_tablo.py
```

These six scripts run on the files in this repository, without network access or an API key; the first five rewrite the stored results, and the last writes the supplementary tables to `v2/cikti`. The analyses were run with Python 3.13 on Windows.

The other scripts need data that are not included:

- **GEM-15 terrain model.** `analiz_volkan.py`, `volkan_kapsam.py` and the figures expect a mosaic of the DTM band at `results/GEM15_DTM_UTM36N.tif` (EPSG:32636, 15 m, 11340 × 7560 cells, upper left corner 547950 E, 4309200 N). The window images are drawn from GEM-15 by `pencere.py`, `opus_goruntu.py`, `kimliksiz.py`, `yineleme.py`, `eski.py` and `volkan.py`; `analiz_sayisal.py` needs the arrays written by `sayisal.py`.
- **Supplementary table of Uslular et al. (2021).** `volkan_s1.py` reads it and writes the corrected inventory with coordinates, which `hakem_duzeltme.py`, `hakem2.py`, `karo_siniri.py`, `maar_kiyas.py`, `makale_tablo.py` and `makale_sekil.py` use. The table is available with the journal article and is not redistributed. The outputs of these scripts that contain no measured coordinates are included. `maar_kiyas.py` also reads lithology labels from a third-party map, which are left out.
- **Geological Map of Türkiye, 1:500,000 (MTA).** Units read from the online map at 173 points, one of the inputs of `hakem_duzeltme.py`, are not redistributed; only the counts are given, in `v2/sonuc/hakem_duzeltme/ozet.json`.
- **CCDB and Global Volcanism Program files**, for repeating the site selection (`sahalar.py`, `yineleme.py`, `konum_hatasi.py`).

New model calls need an Anthropic API key and cost money; they are not required to reproduce the results.

## Limits

The lists of older calderas and older volcanoes were compiled with the help of generative AI and were not checked by a volcanologist. Predictions without an inventory match are sites for further investigation, not new volcanoes or calderas. Positions digitised from the map are approximate.

The code was written with a Claude-based coding assistant (Anthropic).

## Licence

Code: MIT (`LICENSE`). Data, protocols and results: CC BY-NC 4.0 (`LICENSE-DATA.md`, which also lists the third-party sources).
