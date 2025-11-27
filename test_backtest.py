"""Quick test to verify grid backtest works"""
import subprocess
import sys

print("Running grid backtest test...")
print("=" * 60)

result = subprocess.run(
    [
        sys.executable,
        "src/backtest/backtest_grid.py",
        "BTCUSDT",
        "45000",
        "55000",
        "10",
        "0.001",
        "--start-date", "2024-01-01",
        "--end-date", "2024-01-03",
        "--interval", "1d"
    ],
    cwd=r"c:\abhijeet\myproject\binance-bot",
    capture_output=True,
    text=True
)

print("STDOUT:")
print(result.stdout)
print("\nSTDERR:")
print(result.stderr)
print("\nReturn code:", result.returncode)
print("=" * 60)

if result.returncode == 0:
    print("✅ Backtest completed successfully!")
else:
    print("❌ Backtest failed!")
