import os
import sys
import types
import unittest
from unittest import mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PySide6.QtWidgets import QApplication

from ok.ui.qt.about import AboutTab as about_module
from ok.ui.qt.about.AboutTab import AboutTab

QQ_URL = 'https://qm.qq.com/q/test'
OURS = [{'name': '队伍工坊', 'url': 'https://github.com/wk321425/coco-ww-char-code'}]


def make_config(card=True, **extra):
    config = {
        'gui_title': 'coco-ww',
        'version': 'v0.0.0',
        'links': {'default': {'github': 'https://github.com/wk321425/coco-ww', 'qq_group': QQ_URL}},
    }
    if card:
        config['qq_group_card'] = {'image': os.path.join(ROOT, 'icons', 'qq_group.png'), 'number': '1085969400'}
    config.update(extra)
    return config


class AboutTabTest(unittest.TestCase):
    """关于页: 「加入Q群」点开是群名片 (二维码 + 复制群号 + 打开加群页); 相关项目按 config 列。"""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make_tab(self, config):
        # 不带 get_version_list 的替身: 不建「应用更新」那块
        tab = AboutTab(config, pyappify_module=types.SimpleNamespace())
        tab.resize(1200, 800)
        tab.show()
        self.addCleanup(tab.deleteLater)
        return tab

    def test_qq_button_toggles_group_card(self):
        tab = self.make_tab(make_config())
        button = tab.link_buttons['qq_group']
        self.assertEqual(button.text(), '加入Q群')
        with mock.patch.object(about_module, 'QDesktopServices') as desktop:
            button.click()
            popover = tab.qq_group_popover()
            self.assertTrue(popover.isVisible())
            desktop.openUrl.assert_not_called()
            self.assertFalse(popover.card_label.pixmap().isNull(), '二维码图要读得到')
            self.assertEqual(popover.card_label.width(), popover.CARD_WIDTH)
            button.click()
            self.assertFalse(popover.isVisible(), '再点一次收起')

    def test_copy_number_and_open_page(self):
        tab = self.make_tab(make_config())
        tab.link_buttons['qq_group'].click()
        popover = tab.qq_group_popover()
        popover.copy_button.click()
        self.assertEqual(QApplication.clipboard().text(), '1085969400')
        with mock.patch.object(about_module, 'QDesktopServices') as desktop:
            popover.open_button.click()
            self.assertEqual(desktop.openUrl.call_args[0][0].toString(), QQ_URL)
        self.assertFalse(popover.isVisible(), '打开加群页后收起')

    def test_without_card_opens_link_directly(self):
        tab = self.make_tab(make_config(card=False))
        with mock.patch.object(about_module, 'QDesktopServices') as desktop:
            tab.link_buttons['qq_group'].click()
            self.assertEqual(desktop.openUrl.call_args[0][0].toString(), QQ_URL)
        self.assertIsNone(tab._qq_group_popover)

    def test_other_projects_follow_config(self):
        self.assertEqual(AboutTab._other_projects(make_config(other_projects=OURS)), OURS)
        defaults = [p['url'] for p in AboutTab._other_projects(make_config())]
        self.assertIn('https://github.com/ok-oldking/ok-script', defaults, '没配就还是 ok-script 那一串')


class AppConfigTest(unittest.TestCase):
    """GB 口径: GitHub/download 按钮按本 fork 配置; 上游 v2.0.4 的 Q 群入口与本 fork
    不适用（上游作者的社区信息）, config 已摘除——相关项目区块置空不渲染。"""

    def test_projects_and_qq_group(self):
        from config import config
        self.assertEqual(config['links']['default']['github'], 'https://github.com/Moore-king/coco-ww-GB')
        self.assertEqual(config['links']['default']['download'],
                         'https://github.com/Moore-king/coco-ww-GB/releases/latest')
        # 上游 Q 群入口已摘除: 缺键时框架自动不渲染按钮(AboutTab 缺 url 即 skip)
        self.assertNotIn('qq_group', config['links']['default'])
        self.assertNotIn('qq_group_card', config)
        # 相关项目置空 = 区块不渲染; _other_projects 不回退到 ok-script 默认串
        self.assertEqual(config.get('other_projects'), [])
        self.assertEqual(AboutTab._other_projects(config), [])

