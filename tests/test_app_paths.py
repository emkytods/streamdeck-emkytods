import os
import unittest

from app_paths import detection_images_directory, icons_directory


class AppPathsTests(unittest.TestCase):
    def test_resource_directories_are_next_to_config_file(self):
        config_file = os.path.join("C:\\", "StreamDeck", "config.json")

        self.assertEqual(icons_directory(config_file), os.path.join("C:\\StreamDeck", "icones"))
        self.assertEqual(
            detection_images_directory(config_file),
            os.path.join("C:\\StreamDeck", "images_detection"),
        )
