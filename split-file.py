from pathlib import Path

input_file = Path("gepaldmp_Paleo.txt")

with open(input_file, "r", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()

total_lines = len(lines)
mid = total_lines // 2

part1_file = input_file.with_name(f"{input_file.stem}_part1.txt")
part2_file = input_file.with_name(f"{input_file.stem}_part2.txt")

with open(part1_file, "w", encoding="utf-8") as f:
    f.writelines(lines[:mid])

with open(part2_file, "w", encoding="utf-8") as f:
    f.writelines(lines[mid:])

print(f"Total lines: {total_lines}")
print(f"Written: {part1_file.name} ({mid} lines)")
print(f"Written: {part2_file.name} ({total_lines - mid} lines)")