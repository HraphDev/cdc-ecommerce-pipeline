# Session 1: Scoping and Project Management

Project B05: CDC pipeline to an analytics warehouse for an e-commerce platform.
Student: [your name]. Supervisor: Pr. Nassim Bout. Date: [date].

## Delivered

1. **Scoping note and roadmap:** project summary, objectives, scope (in and out), key assumption, risks and a provisional 8-session roadmap. Validated by the supervisor.
2. **Working language:** English for all deliverables (note, specification, code comments, README, report, slides, demo).
3. **Project management method:** Kanban, with a Notion board built from Notion's Kanban template (columns: Backlog, Ready, In progress, Review, Done). Card properties: lot, MoSCoW priority, Blocked tag. Work in progress is limited. Board link: [add link].
4. **Git repository:** initialized and pushed to GitHub, with the agreed structure (ingestion, warehouse, dashboard, docs, tests, data), README, license and `.gitignore`. Repository link: [add link].

## Decisions

- Log-based CDC with Debezium on PostgreSQL, events published on Kafka.
- Olist Brazilian E-commerce dataset as the data source, plus a small change simulator, because Olist is a static dataset.
- Branch-per-task workflow with pull requests; commit messages in English.

## Risks identified

- Docker stack too heavy for a laptop (Kafka, Debezium, warehouse, BI).
- Learning curve of Debezium and Kafka.
- Static dataset provides no real changes.

## Next steps (Session 2)

- Detailed specification and state of the art.
- Prioritized backlog.
- Target architecture v1.