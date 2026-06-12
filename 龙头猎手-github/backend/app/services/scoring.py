"""评分服务 - 统一评分管理"""
from typing import List, Dict, Optional
from app.services.first_to_second import FirstToSecondEngine
from app.services.weak_to_strong import WeakToStrongModel
from app.services.dragon_identification import DragonIdentificationSystem
from app.services.concept_heat import ConceptHeatEngine
from datetime import date
import logging

logger = logging.getLogger(__name__)


class ScoringService:
    """统一评分服务, 管理所有评分流程"""

    def __init__(self):
        self.first_second_engine = FirstToSecondEngine()
        self.weak_strong_model = WeakToStrongModel()
        self.dragon_system = DragonIdentificationSystem()
        self.concept_heat = ConceptHeatEngine()

    def run_all(self, trade_date: Optional[date] = None) -> Dict:
        """运行所有策略"""
        if trade_date is None:
            trade_date = date.today()

        logger.info(f"=== 运行全策略评分: {trade_date} ===")

        results = {
            "date": trade_date.isoformat(),
            "concept_heat": [],
            "first_to_second": [],
            "weak_to_strong": [],
            "dragon": [],
        }

        # 1. 题材热度
        try:
            concepts = self.concept_heat.get_concept_data(trade_date)
            self.concept_heat.save_heat_results(concepts, trade_date)
            results["concept_heat"] = concepts[:10]
            logger.info(f"题材热度完成: {len(concepts)}个")
        except Exception as e:
            logger.error(f"题材热度失败: {e}")

        # 2. 一进二选股
        try:
            first_second = self.first_second_engine.run_strategy(trade_date)
            results["first_to_second"] = first_second
            logger.info(f"一进二选股完成: {len(first_second)}只")
        except Exception as e:
            logger.error(f"一进二选股失败: {e}")

        # 3. 竞价弱转强
        try:
            codes = [s["code"] for s in results["first_to_second"]]
            wts = self.weak_strong_model.run_analysis(trade_date, codes)
            results["weak_to_strong"] = wts
            logger.info(f"弱转强完成: {len(wts)}只")
        except Exception as e:
            logger.error(f"弱转强失败: {e}")

        # 4. 龙头识别
        try:
            dragons = self.dragon_system.run_identification(trade_date)
            results["dragon"] = dragons
            logger.info(f"龙头识别完成: {len(dragons)}只")
        except Exception as e:
                    logger.error(f"龙头识别失败: {e}")

        return results
