# Data

`smart_building_education_dataset.xlsx` holds one row per educational offer (sheet `courses`), the
`data_dictionary` sheet that drives the app, the `vocabulary` sheet with the harmonised values, and the
`sources` sheet. See the `README` sheet inside the workbook and `docs/data_model.md`.
`guest_lectures_dataset.xlsx` is the separate dataset of the Overview guest lecturers page (sheets `lectures`,
`lecturers`, `data_dictionary`, `vocabulary`); only lecturers who agreed to publication are shown.
Close the files in Excel before committing (Excel lock files `~$*.xlsx` are git-ignored).
