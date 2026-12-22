# AIGW201 coursework mapping

The official requirements come from the supplied Coursework - AIGW201.docx. The brief leaves the deadline blank. Check CMS for the submission deadline. The project brief specifies the retail application scope, two models, administration screens and technology stack.

| Official requirement | Implementation | Evidence |
|---|---|---|
| Task 1. An English-language chatbot that supports analysis and prediction or classification | `app/ai`, `app/routes/chat.py` and the frontend assistant | Conversations stored in SQLite, the `/chat` API and the testing guide |
| Task 2. At least one model and one pipeline | `app/machine_learning` and `app/services/training.py` | Two trained models and JSON, CSV and PNG outputs in `reports` |
| Task 3. Function calling | `app/ai/tool_registry.py` and `app/ai/function_calling.py` | A simulated SDK round-trip test covering multiple tools and real local results |
| A single PDF under 5 MB | `scripts/build_report.py` | A report with selectable Python, results, figures and references |

The student should explain the problem choice, interpret the baseline and any additional experiments, describe how time-based leakage was prevented, discuss limitations and verify a live Gemini business-tool call when possible. Follow the module's attribution requirements and submit the PDF through CMS.
