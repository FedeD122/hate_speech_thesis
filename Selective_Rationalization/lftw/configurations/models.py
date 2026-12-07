from typing import List
import torch as th

from cinnamon.configuration import Param
from cinnamon.registry import RegistrationKey, register_class
from pyhighlights.components.models.spp.base import SPPBackbone
from pyhighlights.configurations.fr import GRUFRConfig
from pyhighlights.configurations.mcd import GRUMCDConfig

from pyhighlights.utility.losses import Loss

from pyhighlights.configurations.keys import (
    CLASSIFICATION_LOSS,
    FULL_CLASSIFICATION_LOSS,
    DISCREPANCY_LOSS,
)
from lftw.configurations.keys import (
    LFTW_BACKBONE,
    LFTW_SPARSITY_LOSS_ETHNICITY,
    LFTW_SPARSITY_LOSS_GENDER,
    LFTW_SPARSITY_LOSS_RELIGION,
    LFTW_SPARSITY_LOSS_SEXOR,
    LFTW_SPARSITY_LOSS_CONDITIONAL_ETHNICITY,
    LFTW_SPARSITY_LOSS_CONDITIONAL_RELIGION,
    LFTW_SPARSITY_LOSS_CONDITIONAL_GENDER,
    LFTW_SPARSITY_LOSS_CONDITIONAL_SEXOR,
    LFTW_CONTIGUITY_LOSS,
    CROSS_ENTROPY_ETHNICITY_LOSS,
    FULL_CLASSIFICATION_LOSS_ETHNICITY,
    CROSS_ENTROPY_GENDER_LOSS,
    CROSS_ENTROPY_RELIGION_LOSS,
    CROSS_ENTROPY_SEXOR_LOSS,
    LFTW_ADAM,
    LFTW_ADAM2
)
from lftw.configurations.keys import (
    NAMESPACE,
)

from pyhighlights.configurations.optimizers import AdamConfig

@register_class(
    name="optimizer",
    tags={"adam", "lftw", "ethnicity", "sexual_orientation"},
    namespace=NAMESPACE,
    component="torch.optim.Adam",
)
class LFTWAdamConfig(AdamConfig):
    lr: float = Param(2e-4, gt=0.0) 
    weight_decay: float = Param(0.0, ge=0.0)

@register_class(
    name="optimizer",
    tags={"adam", "lftw", "religion", "gender"},
    namespace=NAMESPACE,
    component="torch.optim.Adam",
)
class LFTWAdamConfig2(AdamConfig):
    lr: float = Param(1e-4, gt=0.0) 
    weight_decay: float = Param(0.0, ge=0.0)

@register_class(
    name="model",
    tags={"fr", "lftw"},
    namespace=NAMESPACE,
    component="pyhighlights.components.models.spp.fr.FR",
)
class LFTWFRConfig(GRUFRConfig):
    selector_backbones: RegistrationKey[SPPBackbone] = Param(LFTW_BACKBONE)
    
    losses: List[RegistrationKey[Loss]] = Param(
        [CLASSIFICATION_LOSS, 
         #LFTW_SPARSITY_LOSS, 
         #LFTW_CONTIGUITY_LOSS
         ]
    )


    optimizer: RegistrationKey[th.optim.Optimizer] = Param(LFTW_ADAM) 


@register_class(
    name="model", tags={"fr", "lftw", "ethnicity"}, namespace=NAMESPACE,
    component="pyhighlights.components.models.spp.fr.FR",
)
class LFTWEthnicityFRConfig(LFTWFRConfig):
    losses: List[RegistrationKey[Loss]] = Param(
        [CROSS_ENTROPY_ETHNICITY_LOSS,
         LFTW_SPARSITY_LOSS_ETHNICITY,
         LFTW_CONTIGUITY_LOSS
         ]
    )

@register_class(
    name="model", tags={"fr", "lftw", "ethnicity", "conditional"}, namespace=NAMESPACE,
    component="pyhighlights.components.models.spp.fr.FR",
)
class LFTWEthnicityFR_COND_Config(LFTWFRConfig):
    losses: List[RegistrationKey[Loss]] = Param(
        [CROSS_ENTROPY_ETHNICITY_LOSS,
         LFTW_SPARSITY_LOSS_CONDITIONAL_ETHNICITY,
         #LFTW_CONTIGUITY_LOSS
         ]
    )



@register_class(
    name="model", tags={"fr", "lftw", "gender"}, namespace=NAMESPACE,
    component="pyhighlights.components.models.spp.fr.FR",
)
class LFTWGenderFRConfig(LFTWFRConfig):
    losses: List[RegistrationKey[Loss]] = Param(
        [CROSS_ENTROPY_GENDER_LOSS,
         LFTW_SPARSITY_LOSS_GENDER,
         #LFTW_CONTIGUITY_LOSS
         ])

    optimizer: RegistrationKey[th.optim.Optimizer] = Param(LFTW_ADAM2) 

@register_class(
    name="model", tags={"fr", "lftw", "gender", "conditional"}, namespace=NAMESPACE,
    component="pyhighlights.components.models.spp.fr.FR",
)
class LFTWGenderFR_COND_Config(LFTWFRConfig):
    losses: List[RegistrationKey[Loss]] = Param(
        [CROSS_ENTROPY_GENDER_LOSS,
         LFTW_SPARSITY_LOSS_CONDITIONAL_GENDER,
         #LFTW_CONTIGUITY_LOSS
         ])

    optimizer: RegistrationKey[th.optim.Optimizer] = Param(LFTW_ADAM2) 



@register_class(
    name="model", tags={"fr", "lftw", "religion"}, namespace=NAMESPACE,
    component="pyhighlights.components.models.spp.fr.FR",
)
class LFTWReligionFRConfig(LFTWFRConfig):
    losses: List[RegistrationKey[Loss]] = Param(
        [CROSS_ENTROPY_RELIGION_LOSS,
         LFTW_SPARSITY_LOSS_RELIGION,
         ])

    optimizer: RegistrationKey[th.optim.Optimizer] = Param(LFTW_ADAM2) 

@register_class(
    name="model", tags={"fr", "lftw", "religion", "conditional"}, namespace=NAMESPACE,
    component="pyhighlights.components.models.spp.fr.FR",
)
class LFTWReligionFR_COND_Config(LFTWFRConfig):
    losses: List[RegistrationKey[Loss]] = Param(
        [CROSS_ENTROPY_RELIGION_LOSS,
         LFTW_SPARSITY_LOSS_CONDITIONAL_RELIGION,
         ])

    optimizer: RegistrationKey[th.optim.Optimizer] = Param(LFTW_ADAM2) 


@register_class(
    name="model", tags={"fr", "lftw", "sexual_orientation"}, namespace=NAMESPACE,
    component="pyhighlights.components.models.spp.fr.FR",
)
class LFTWSexOrFRConfig(LFTWFRConfig):
    losses: List[RegistrationKey[Loss]] = Param(
        [CROSS_ENTROPY_SEXOR_LOSS,
         LFTW_SPARSITY_LOSS_SEXOR,
         ])

@register_class(
    name="model", tags={"fr", "lftw", "sexual_orientation", "conditional"}, namespace=NAMESPACE,
    component="pyhighlights.components.models.spp.fr.FR",
)
class LFTWSexOrFR_COND_Config(LFTWFRConfig):
    losses: List[RegistrationKey[Loss]] = Param(
        [CROSS_ENTROPY_SEXOR_LOSS,
         LFTW_SPARSITY_LOSS_CONDITIONAL_SEXOR,
         ])