# bibliometric-auto

**A language model skill for bibliometric analysis and science mapping.** [Türkçe](README.tr.md)

`bibliometric-auto` takes a screened dataset, or raw Scopus and Web of Science exports, and produces numbered, captioned and annotated tables and figures. Python scripts do the calculations. The model sets up the analysis with you, runs the scripts, checks the output and reports observations without interpretation.

The skill was developed in the context of:

> Sarıtepeci, M. (2026). Mapping research on artificial intelligence in blended learning: A bibliometric analysis. *Instructional Technology and Lifelong Learning, 7*, 108–152. https://doi.org/10.52911/itall.2098703

It reads the data file of the companion screening skill, [`include-exclude`](https://github.com/mustafasaritepeci/include-exclude-skill), directly. The instructions and settings are in Turkish; tables, figures and reports can be produced in Turkish or English (`"dil": "en"`).

## What it does

| Section | Analyses |
|---|---|
| Overview | Period, documents, sources, authors, citations, document types, database coverage |
| Performance | Annual output and growth, citations by year, sources and Bradford's law, authors and Lotka's law, institutions, countries/regions (SCP/MCP), most cited documents |
| Intellectual structure | Most cited references, co-citation, bibliographic coupling, historiograph, reference publication year spectroscopy, bursts |
| Social structure | Co-authorship, institution and country/region networks |
| Conceptual structure | Keyword frequency, co-occurrence network, thematic map, trend terms, thematic evolution, rising and declining terms, multiple correspondence analysis, topic model |
| Topic-specific | Dictionary-based coding, cross-tabulations with lift, period comparisons, dictionary validation against human coders |
| Gap indicators and sensitivity | Under-represented term and category pairs, themes and regions; stability of clusters |

Output: a Word report, an Excel workbook with every table, PNG figures (300 dpi), cleaned data, VOSviewer files, and a record of all indicators and settings.

The work stops at three checkpoints (data decisions, analysis plan, findings). Analyses the data cannot support are skipped, and the reason is reported.

## Install

The skill consists of an instruction file (`SKILL.md`), reference documents and Python scripts. It can be used in ChatGPT, Claude, Gemini and other language models that can read files and run code.

1. Download `bibliometric-auto.skill` from the [latest release](../../releases/latest). It is a ZIP archive; if your platform asks for a `.zip` file, change the extension.
2. If the platform supports skills, upload the file as a skill. If it does not, attach the file to a conversation and ask the model to follow the instructions in `SKILL.md`.

Code execution must be enabled. The required Python packages are listed in `bibliometric-auto/requirements.txt`. The scripts can also be run on their own (Python 3.9+).

## Use

> Use bibliometric-auto. The attached file is my final dataset; the search date is [date]. My research questions are below. Show me the data report first.

Only the search date is required; every other setting has a default ([settings](bibliometric-auto/references/ayarlar.md)).

Export WoS records as *Plain text – Full Record and Cited References* and Scopus records as CSV with all fields. Without cited references, the intellectual structure cannot be analyzed.

## License

MIT (see [LICENSE](LICENSE)).
