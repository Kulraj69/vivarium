"""Optional actual Mesa Model/DataCollector bridge. Install requirements-mesa.txt."""
import mesa
from .engine import Config, World

class VivariumMesaModel(mesa.Model):
    """Mesa owns experiment stepping and data collection; Core alone owns state."""
    def __init__(self, config: Config):
        super().__init__(seed=config.seed)
        self.world=World(config)
        self.datacollector=mesa.DataCollector(model_reporters={
            "day":lambda m:m.world.day,
            "employed":lambda m:int((m.world.job>=0).sum()),
            "shortfall":lambda m:m.world.history[-1]["shortfall"] if m.world.history else 0,
            "money_total":lambda m:int(m.world.cash.sum()),
            "food_stock":lambda m:int(m.world.stock.sum())})
        self.datacollector.collect(self)

    def step(self):
        if not self.running: return
        self.world.step()
        self.datacollector.collect(self)
        self.running=self.world.day<self.world.config.days
