import json
from pathlib import Path

def getFolder(foldername="data", create_if_not_exist=True):
  folder = Path.cwd() / (foldername or "data")
  if create_if_not_exist:
    folder.mkdir(parents=True, exist_ok=True)
  return str(folder)

def getFilePath(filename, folder=None, create_if_not_exist=True):
  folder_path = Path(getFolder(folder, create_if_not_exist))
  return str(folder_path / filename)

def loadJson(filename, defval={}, folder=None, create_if_not_exist=True):
  try:
    if folder is not None:
       path = Path(getFilePath(filename, folder, create_if_not_exist))
    else:
      path = Path(filename)

    if not path.exists():
      return defval

    with path.open("r", encoding="utf-8") as file:
      return json.load(file) or defval
  except Exception as e:
    print(f"ERR {str(e)}")
    return defval