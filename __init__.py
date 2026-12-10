#!/usr/bin/env python
# Calibre plugin "Fanfic Tagger"
# Tags fanfiction (AO3, FanFiction.net, Wattpad) from what the EPUB contains: type, ship,
# rating, length, era. Also imports a folder of downloaded EPUBs.

from calibre.customize import InterfaceActionBase


class FanficTaggerPlugin(InterfaceActionBase):
    name = 'Fanfic Tagger'
    description = ('Étiquette les fanfictions (AO3, FanFiction.net, Wattpad) : ship, rating, longueur '
                   'et époque, à partir des métadonnées de l\'EPUB.')
    supported_platforms = ['windows', 'osx', 'linux']
    author = 'lostquill (with Claude)'
    version = (1, 4, 0)
    # Developed and tested with Calibre 9.19.0.
    minimum_calibre_version = (6, 0, 0)

    actual_plugin = 'calibre_plugins.fanfic_tagger.ui:FanficTaggerAction'

    def is_customizable(self):
        return True

    def config_widget(self):
        from calibre_plugins.fanfic_tagger.config import ConfigWidget
        return ConfigWidget()

    def save_settings(self, config_widget):
        config_widget.save_settings()
