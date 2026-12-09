# Экспорт в Word

Запускайте из корня проекта через `uv` или через Python 3.11+ с установленным `python-docx`.

```powershell
uv run --script tools/export_word.py draft.txt output/report.docx
uv run --script tools/export_word.py draft.txt output/report.doc
python tools/export_word.py draft.txt output/report.docx
```

Из файла `.txt` в UTF-8 скрипт создаёт редактируемый абзац для каждой строки и сохраняет пустые строки. Для отчёта с таблицами, изображениями и стилями передайте собранный `.docx` вместо `.txt`. При сохранении в `.docx` такой документ будет скопирован без изменений.

Для `.doc` нужен LibreOffice. Скрипт ищет его в `PATH` и в стандартной папке установки. Для переносной копии укажите исполняемый файл явно.

```powershell
uv run --script tools/export_word.py draft.docx output/report.doc --soffice 'C:/Apps/LibreOffice/program/soffice.com'
```

Скрипт печатает одну строку JSON с абсолютным путём и форматом результата. При совпадении имён подбирает суффикс `-2`, `-3` и так далее. При ошибке печатает причину в `stderr` и возвращает ненулевой код.
