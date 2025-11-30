"""
Análisis de Logs - CompraRata
Día 8: Consolidación de logging
"""

from pathlib import Path


def analyze_logs():
    print("=" * 70)
    print("ANÁLISIS DE LOGS")
    print("=" * 70)

    log_file = Path("info.log")

    if not log_file.exists():
        print("⚠️ Archivo info.log no encontrado")
        return

    with open(log_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # Contadores
    levels = {"ERROR": 0, "WARNING": 0, "INFO": 0, "DEBUG": 0}
    errors = []
    warnings = []

    for line in lines:
        for level in levels.keys():
            if f" - {level} - " in line:
                levels[level] += 1
                if level == "ERROR":
                    errors.append(line.strip())
                elif level == "WARNING":
                    warnings.append(line.strip())

    print(f"\n📊 Total líneas: {len(lines)}")
    print("\n📋 Por nivel:")
    for level, count in levels.items():
        emoji = {"ERROR": "❌", "WARNING": "⚠️", "INFO": "ℹ️", "DEBUG": "🐛"}
        print(f"  {emoji.get(level, '📝')} {level:10s}: {count}")

    if errors:
        print(f"\n❌ Últimos errores ({len(errors)}):")
        for err in errors[-5:]:
            print(f"  {err[:100]}...")

    if warnings:
        print(f"\n⚠️ Últimas advertencias ({len(warnings)}):")
        for warn in warnings[-5:]:
            print(f"  {warn[:100]}...")

    print("\n" + "=" * 70)
    print("✅ ANÁLISIS COMPLETADO")
    print("=" * 70)


if __name__ == "__main__":
    analyze_logs()
