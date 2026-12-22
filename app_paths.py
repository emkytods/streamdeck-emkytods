"""Paths of the resources created next to the configuration file."""

import os


def icons_directory(config_file):
    return os.path.join(os.path.dirname(os.path.abspath(config_file)), "icones")


def detection_images_directory(config_file):
    return os.path.join(os.path.dirname(os.path.abspath(config_file)), "images_detection")
