# Research question

Where will the next ground-mounted solar park in Bavaria be built, and does a model trained before the 2023 rule change still work after it?

## Why 2023

The German Renewable Energy Sources Act (EEG) supports solar parks in a strip along motorways and railways. The strip has been widened in steps:

| Period | Strip width | Source |
|---|---|---|
| 2009 to 2020 | 110 m | [Mittelstädt et al. 2025](https://doi.org/10.1016/j.rser.2024.114978) |
| 2021 to 2022 | 200 m | [Freshfields briefing on the EEG 2021](https://www.freshfields.com/en/our-thinking/briefings/2021/01/the-amendment-of-the-german-renewable-energy-act-eeg-2021-4390) |
| from 2023 | 500 m | [EEG § 37](https://www.gesetze-im-internet.de/eeg_2014/__37.html) |

Also since 1 January 2023, solar parks within 200 m of a motorway or a main railway line with at least two tracks are privileged under building law (§ 35 BauGB), so they normally need no local development plan ([Stiftung Umweltenergierecht 2023](https://stiftung-umweltenergierecht.de/wp-content/uploads/2023/02/2023-02-16_Wuerzburger-Bericht_Aussenbereichsprivilegierung-PV-Freiflaechenanlagen.pdf)).

A model trained on parks built up to 2022 learns the old rules. Parks built from 2023 show whether what it learned still holds.

## Closest earlier work

- [Mittelstädt et al. 2025](https://doi.org/10.1016/j.rser.2024.114978) is the closest study. It measures how much ground-mounted solar in Germany stands next to railways, federal roads and motorways, using plants in operation up to 20 April 2023.
  - 39 % of the solar area in Germany lies within 500 m of such a route, and 40 % in Bavaria, the state with the largest solar area.
  - The 200 m and 500 m strips were used many years before they were supported, and the share of new area near transport routes has been falling since 2018.
  - It is descriptive. The authors name the missing statistical methods as a limitation and leave the effect of the 2023 changes to future research.
- [Wu et al. 2026](https://doi.org/10.1088/1748-9326/ae5faa) predict solar and wind sites in the United States with logistic regression, lasso, random forest and XGBoost, using random background sites. Projects from 2017 to 2023 are pooled, with no test before and after a policy change.
- [Global Solar Siting 2026](https://arxiv.org/abs/2611.08831) (preprint) trains on 38,591 solar farms worldwide and tests on later ones, with a median ROC-AUC of 0.90 over 13 countries (0.86 for Germany). It uses satellite embeddings, not named features, and does not test a policy change.
- [Sun et al. 2023](https://doi.org/10.1016/j.enconman.2023.117198) model the location choice of large solar plants with interpretable machine learning and a national inventory. Only the bibliographic record was accessible.
- [Frey et al. 2019](https://doi.org/10.1016/j.envsoft.2019.03.006) model about 1.4 million solar installations in Germany per county and municipality, not single sites. Only the abstract was accessible.

A web search on 30 December 2026 found no study that trains a siting model before the 2023 change and tests it after the change, for Bavaria or for Germany. The search was not a systematic review, and the literature database Crossref could only be used for single records.

## What this project adds

One state in detail, features that can be explained, and a direct test of the model across the rule change.

## What it cannot show

- A park that started in 2023 may have been planned under the old rules, so the change can show up late in the data.
- A drop in performance after 2023 does not prove that the rule change caused it. Prices, grid access and other rules changed as well.
- Places without a solar park are not bad places. They only have no park yet, so the score is relative and not a probability of construction.
