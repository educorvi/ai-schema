# ai_schema

Autor: Lars Walther

"Vibe-Coded" Prototyp-Package für die Entwicklung eines Assistenz-Schema. Mit dem Assistenz-Schema soll die Verbindung zwischen Formularmodellen (JSON-Schema / UI-Schema) und einem LLM (Chatbot) hergestellt werden, das die Benutzer:innen beim Ausfüllen der Formulare unterstützen soll. Das Assistenz-Schema soll
dabei bewusst separat vom JSON-Schema und UI-Schema erzeugt werden. Allerdings soll ein Merger in ein
JSON-Schema möglich sein.

Das JSON-Schema soll wiederum in andere, LLM-konformere Formate konvertiert werden können.

## Table of Contents

- [Package-Struktur](#package-struktur)
- [Installation](#installation)
- [Lizenz](#license)

## Package-Struktur

``` bash
ai-schema
├── LICENSE.txt
├── README.md
├── pyproject.toml
├── src
│ └── ai_schema
│     ├── __about__.py
│     ├── __init__.py
│     ├── assist_meta_schema.json #Meta-Schema für Assistenz-Schema
│     ├── fahrtkosten.merged.llm.de.json #Beispiel-Merger in JSON-Schema
│     ├── jsonschema.json #Beispiel simples JSON-Schema mit einem Feld
│     ├── locales
│     │ ├── de
│     │ │ 	└── assist-de.json #Assistenz-Schema (deutsch)
│     │ └── en
│     │     └── assist-en.json #Assistenz-Schema (englisch)
│     └── merger.py #Script zum Mergen der Assistenz-Schema ins JSON-Schema 
└── tests
    ├── __init__.py
    └── validate_assist_docs.py #Beispieltest für die Validierung eines Assistenz-Schema
```

## Installation

```console
pip install ai-schema
```

## Lizenz

`ai-schema` is distributed under the terms of the [MIT](https://spdx.org/licenses/MIT.html) license.
