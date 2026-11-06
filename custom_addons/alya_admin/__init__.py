from . import controllers
from . import models


def post_init_hook(env):
    # Reprend la correspondance catégories → rayons codée dans alya_shop_3d.
    env["alya.shop3d.config"].sudo()._alya_default_config().action_load_default_mapping()
