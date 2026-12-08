# Documentation

| Document | Content |
|---|---|
| [architecture.md](architecture.md) | How the app is organised: pages, shared components, callbacks and data flow |
| [data_model.md](data_model.md) | The Excel datasets (education offers; guest lectures): sheets, column groups, data dictionary, vocabulary, how to add data |
| [development.md](development.md) | Local setup (uv, PyCharm), running, tests, code checks, CI, Git workflow |
| [deployment.md](deployment.md) | Docker / Google Cloud Run deployment |
| [project_graph_explorer/](project_graph_explorer/) | Interactive HTML map of the code (files, imports, function calls, callback inputs/outputs) and the script that regenerates it |

Open `project_graph_explorer/NSBI_education_project_explorer.html` in a web browser for an interactive overview of
the code. Regenerate it after code changes (see [project_graph_explorer/README.md](project_graph_explorer/README.md)).
