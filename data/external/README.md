# External data

## graff2025_admixture_pairs.csv

Genetic contact (admixture) pairs between populations, at the level of the
languages they speak (Glottocodes). Rows are copied without change from
`output/contact-pairs-tli.csv` and `output/contact-pairs-gbi.csv` of:

Graff, A., Blasi, D., Ringen, E., Bajić, V., Bavelier, D., Shimizu, K. K.,
Pakendorf, B., Barbieri, C., & Bickel, B. (2025). Data and code for: Patterns of
genetic admixture reveal similar rates of borrowing across diverse scenarios of
language contact. Zenodo. https://doi.org/10.5281/zenodo.15263706
(license: CC-BY 4.0)

Accompanying article: Graff et al. (2025), Science Advances 11(35), eadv7521.
https://doi.org/10.1126/sciadv.adv7521

Columns: target_glottocode, source_glottocode (the admixed population's
language and the source population's language), pair_id and broad_pair_id
(the authors' identifiers), origin_file (which of the two tables).

The admixture pairs were defined by the authors from genetic data alone
(ADMIXTURE, FST, F3), independently of any lexical borrowing data. Only the
two small tables were extracted from the 11.6 GB archive (ranged download of
the zip's central directory and the two entries).
