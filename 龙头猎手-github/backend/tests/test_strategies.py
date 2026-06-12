"""测试 - 策略引擎测试"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import date, timedelta
from app.services.first_to_second import FirstToSecondEngine
from app.services.weak_to_strong import WeakToStrongModel
from app.services.dragon_identification import DragonIdentificationSystem
from app.services.backtest_engine import BacktestEngine
from app.services.concept_heat import ConceptHeatEngine


def test_concept_heat():
    """测试题材热度引擎"""
    engine = ConceptHeatEngine()
    results = engine.get_concept_data()
    assert isinstance(results, list)
    print(f"[PASS] 题材热度: {len(results)}个题材")


def test_first_to_second():
    """测试一进二策略"""
    engine = FirstToSecondEngine()
    yesterday = date.today() - timedelta(days=3)
    candidates = engine.get_yesterday_first_boards(yesterday)
    print(f"[INFO] 昨日首板: {len(candidates)}只")
    screened = engine.screen_first_boards(candidates)
    print(f"[INFO] 筛选后: {len(screened)}只")
    assert isinstance(screened, list)


def test_weak_to_strong():
    """测试弱转强模型"""
    model = WeakToStrongModel()
    codes = ["000001", "000002", "600001"]
    results = model.run_analysis(candidate_codes=codes)
    assert isinstance(results, list)
    print(f"[PASS] 弱转强: {len(results)}只")


def test_dragon_identification():
    """测试龙头识别"""
    dragon = DragonIdentificationSystem()
    results = dragon.run_identification()
    assert isinstance(results, list)
    print(f"[PASS] 龙头识别: {len(results)}只")


def test_backtest():
    """测试回测引擎"""
    engine = BacktestEngine(initial_capital=100000)
    result = engine.run_backtest(
        date(2024, 1, 1),
        date(2024, 1, 31),
    )
    assert "total_trades" in result
    print(f"[PASS] 回测: {result.get('total_trades', 0)}笔交易")


if __name__ == "__main__":
    print("=== 一进二龙头猎手 - 单元测试 ===\n")

    tests = [
        test_concept_heat,
        test_first_to_second,
        test_weak_to_strong,
        test_dragon_identification,
        test_backtest,
    ]

    passed = 0
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"[FAIL] {test.__name__}: {e}")

    print(f"\n=== 结果: {passed}/{len(tests)} 通过 ===")
