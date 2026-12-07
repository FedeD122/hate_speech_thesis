from cinnamon.configuration import Configuration, Param
from cinnamon.registry import register_class

from lftw.configurations.keys import NAMESPACE

@register_class(
    name="callback",
    tags={"lftw", "early_stopping", "loss"},
    namespace=NAMESPACE,
    component="pyhighlights.components.callbacks.WarmupEarlyStopping",
)
class EarlyStoppingConfig(Configuration):

    patience: int = Param(30, ge=0)
    monitor: str = Param("val_loss")