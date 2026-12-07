from pathlib import Path

def divide_into(filepath,size_byte = 100 * 1024 * 1024):
  with open(filepath,"rb") as f:
    count = -1
    for chunk in iter(lambda: f.read(size_byte), b""):
      count += 1
      with open(f"{filepath}_{count}","wb") as nf:
        nf.write(chunk)
    print("splitted file into multiple files")

def stitched(fileroot):
  file = Path(fileroot)
  if file.is_file():
    return fileroot
  with open(fileroot,"wb") as f:
    count = -1
    while True:
      count += 1
      file = Path(f"{fileroot}_{count}")
      if not file.is_file():
        break
      with open(f"{fileroot}_{count}","rb") as rf:
        f.write(rf.read())

    print(f"stitched {count} files into {fileroot}")
  return fileroot

if __name__ == "__main__":
  p = "E:/repos/graphics_programming/inputs/obj/2fort/2fort.obj"
  divide_into(p)
  stitched(p)