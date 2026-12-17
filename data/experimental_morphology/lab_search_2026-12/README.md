# Laboratory shapes of the 200 screened MOFs: search sheets (December 2026)

## Why

Every shape the pipeline gives is a prediction. The only way to know whether a prediction is right is to compare it
with crystals that chemists actually grew and photographed. So far that comparison exists for 7 MOFs, and 5 match.
Seven is too few to claim the method works, in the same way that a weather app tested on 7 days proves nothing.

Goal: the reported crystal shape for **at least 30** of the 200 MOFs (about 6 per person).

## Why the sheets hold no prediction

The sheets list only the MOF's identity. Record what the paper shows, without looking up what our pipeline predicted.
If the reader knows the prediction, an unclear image tends to be read as a match. Matching is done afterwards, by a
script, against the shapes of the uMOF-MH re-relax run.

## Who does which

| Sheet | Person | MOFs |
|---|---|---|
| `part1_Radha_Krishna.csv` | Radha Krishna | 40 |
| `part2_Isha.csv` | Isha | 40 |
| `part3_Keerthi.csv` | Keerthi | 40 |
| `part4_Kshitij.csv` | Kshitij | 40 |
| `part5_Rohith.csv` | Rohith | 40 |

## How to fill a row (about 5 minutes per MOF)

1. **Find the paper.** Search the CSD refcode (first column) at <https://www.ccdc.cam.ac.uk/structures/> (free
   "Access Structures" search). The entry gives the DOI of the paper that made the crystal. Put it in
   *Paper that made it (DOI)*.
2. **Look for pictures.** Open the paper and its Supporting Information. Look for SEM or optical microscope images of
   the crystals (often in the synthesis section or the SI). Write *SEM*, *optical* or *none*.
3. **Name the shape** with one word from `shape_words.txt`:
   cube, octahedron, rhombic dodecahedron, truncated (name it in Notes), plate / sheet, rod / needle, block / prism,
   lath (flat and long), sphere / irregular / aggregate, not shown in the paper.
   A single-crystal structure paper often only says "colourless block crystals" or "yellow needles": that counts,
   write the word and put "text only, no image" in Notes.
4. **Record the conditions** if given: crystal size, solvent, temperature, and any additive or modulator (for example
   acetic acid, benzoic acid, a surfactant). Additives change the shape on purpose, so a shape grown with one is
   marked and scored separately.
5. **Figure number** of the image, so anyone can check it.

If the paper cannot be opened (paywall), write the DOI and "no access" in Notes; the team can find it through the
college library. Do not guess a shape.

## What happens next

A scoring script, written when the sheets are back, reads the five sheets, maps each word to the pipeline's
shape classes, and compares them with the uMOF-MH shapes. Additive-free crystals with an image count most; text-only
descriptions are reported separately.
