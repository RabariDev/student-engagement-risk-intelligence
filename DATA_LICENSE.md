# Dataset provenance and redistribution

The software is MIT licensed; dataset licences are separate.

`data/raw/uci_dropout.csv` was bundled by the upstream project. It contains
4,424 real records and 36 input columns plus the three-class outcome. Source:
[UCI dataset 697](https://archive.ics.uci.edu/dataset/697/predict),
[DOI 10.24432/C5MC89](https://doi.org/10.24432/C5MC89).

Citation: Realinho, V., Vieira Martins, M., Machado, J., & Baptista, L. (2021).
Predict Students' Dropout and Academic Success [Dataset]. UCI Machine Learning Repository.
Licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as verified
on the UCI dataset page on 26 November 2026. Redistribution and adaptation
require attribution, a licence link and identification of changes.
The bundled raw CSV is preserved; generated tables normalize column names,
derive features and recode Dropout=1 versus Enrolled/Graduate=0. Row-order
identifiers are generated locally and are not institutional student IDs.
The raw file's SHA-256 and verification against the official download are
recorded in `reports/data_provenance.json` when verification succeeds.

Optional OULAD is not bundled or silently downloaded by the training workflow.
Source: [UCI dataset 349](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset),
[DOI 10.24432/C5KK69](https://doi.org/10.24432/C5KK69).
Citation: Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2015). Open University Learning
Analytics dataset [Dataset]. UCI Machine Learning Repository. UCI lists
CC BY 4.0, verified 26 November 2026. Preserve any notices in a separately
obtained distribution. Its rows are a separate cohort and cannot be joined
to UCI 697 as if they represented the same students.

Do not add private student data, contact details or production predictions to Git.
