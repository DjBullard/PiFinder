#!/usr/bin/python
# -*- coding:utf-8 -*-
"""
This module contains the UIPreview class, a UI module for displaying and interacting with camera images.

It handles image processing, including background subtraction and gamma correction, and provides zoom
functionality. It also manages a marking menu for adjusting camera settings and draws reticles and star
selectors on the images.
"""

import sys
import numpy as np
import time

from PIL import Image, ImageChops, ImageOps

from PiFinder.ui.marking_menus import MarkingMenuOption, MarkingMenu
from PiFinder import utils
from PiFinder.ui.base import UIModule
from PiFinder.image_util import (
    gamma_correct_high,
    gamma_correct_med,
    gamma_correct_low,
    subtract_background,
)

sys.path.append(str(utils.tetra3_dir))


class UIPreview(UIModule):
    from PiFinder import tetra3

    __title__ = "CAMERA"
    __help_name__ = "camera"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.reticle_mode = 2
        self.last_update = time.time()
        self.solution = None

        self.zoom_level = 0

        self.capture_prefix = f"{self.__uuid__}_diag"
        self.capture_count = 0

        # the centroiding returns an ndarray
        # so we're initialiazing one here
        self.star_list = np.empty((0, 2))
        self.highlight_count = 0

        # Marking menu definition
        self.marking_menu = MarkingMenu(
            left=MarkingMenuOption(
                label=_("Exposure"),
                menu_jump="camera_exposure",
            ),
            down=MarkingMenuOption(
                label=_("Gamma"),
                callback=MarkingMenu(
                    up=MarkingMenuOption(label=_("Off"), callback=self.mm_change_gamma),
                    left=MarkingMenuOption(
                        label=_("High"), callback=self.mm_change_gamma
                    ),
                    down=MarkingMenuOption(
                        label=_("Medium"),
                        callback=self.mm_change_gamma,
                        selected=True,  # TODO Selected item should be read from config.
                    ),
                    right=MarkingMenuOption(
                        label=_("Low"), callback=self.mm_change_gamma
                    ),
                ),
            ),
            right=MarkingMenuOption(
                label=_("BG Sub"),  # TRANSLATE: Background Subtraction context menu
                callback=MarkingMenu(
                    up=MarkingMenuOption(label=_("Off"), callback=self.mm_change_bgsub),
                    left=MarkingMenuOption(
                        label=_("Full"), callback=self.mm_change_bgsub
                    ),
                    down=MarkingMenuOption(),
                    right=MarkingMenuOption(
                        label=_("Half"),
                        callback=self.mm_change_bgsub,
                        selected=True,  # TODO Selected item should be read from config.
                    ),
                ),
            ),
        )

    def mm_change_gamma(self, marking_menu, menu_item):
        """
        Called to change gamma adjust value
        """
        marking_menu.select_none()
        menu_item.selected = True

        self.config_object.set_option(
            "session.camera_gamma", menu_item.label
        )  # TODO I18N: context menu need display names
        return True

    def mm_change_bgsub(self, marking_menu, menu_item):
        """
        Called to change bg sub amount
        """
        marking_menu.select_none()
        menu_item.selected = True

        self.config_object.set_option("session.camera_bg_sub", menu_item.label)
        return True

    def draw_reticle(self):
        """
        draw the reticle if desired
        """
        reticle_brightness = self.config_object.get_option("camera_reticle", 128)
        if reticle_brightness == 0:
            # None....
            return

        fov = 10.2
        solve_pixel = self.shared_state.solve_pixel(screen_space=True)
        for circ_deg in [4, 2, 0.5]:
            circ_rad = ((circ_deg / fov) * self.display_class.resX) / 2
            bbox = [
                solve_pixel[0] - circ_rad,
                solve_pixel[1] - circ_rad,
                solve_pixel[0] + circ_rad,
                solve_pixel[1] + circ_rad,
            ]
            self.draw.arc(bbox, 20, 70, fill=self.colors.get(reticle_brightness))
            self.draw.arc(bbox, 110, 160, fill=self.colors.get(reticle_brightness))
            self.draw.arc(bbox, 200, 250, fill=self.colors.get(reticle_brightness))
            self.draw.arc(bbox, 290, 340, fill=self.colors.get(reticle_brightness))

    def draw_star_selectors(self):
        # Draw star selectors
        if self.star_list.shape[0] > 0:
            self.highlight_count = 3
            if self.star_list.shape[0] < self.highlight_count:
                self.highlight_count = self.star_list.shape[0]

            # Scale positions and lengths relative to a 128px baseline
            base_dim = min(self.display_class.resX, self.display_class.resY)
            scale = base_dim / 128.0

            for _i in range(self.highlight_count):
                raw_y, raw_x = self.star_list[_i]
                # Centroids come from a larger image; map down then scale up
                star_x = int((raw_x / 4) * scale)
                star_y = int((raw_y / 4) * scale)

                x_direction = 1
                x_text_offset = int(6 * scale)
                y_direction = 1
                y_text_offset = int(-12 * scale)

                # Keep label inside right margin
                if star_x > int(base_dim - (20 * scale)):
                    x_direction = -1
                    x_text_offset = int(-10 * scale)
                # Keep label away from top edge
                if star_y < int(38 * scale):
                    y_direction = -1
                    y_text_offset = int(1 * scale)

                self.draw.line(
                    [
                        (star_x, star_y - int(4 * y_direction * scale)),
                        (star_x, star_y - int(12 * y_direction * scale)),
                    ],
                    fill=self.colors.get(128),
                )

                self.draw.line(
                    [
                        (star_x + int(4 * x_direction * scale), star_y),
                        (star_x + int(12 * x_direction * scale), star_y),
                    ],
                    fill=self.colors.get(128),
                )

                self.draw.text(
                    (star_x + x_text_offset, star_y + y_text_offset),
                    str(_i + 1),
                    font=self.fonts.small.font,
                    fill=self.colors.get(128),
                )

    def update(self, force=False):
        if force:
            self.last_update = 0
        # display an image
        last_image_time = self.shared_state.last_image_metadata()["exposure_end"]
        if last_image_time > self.last_update:
            image_obj = self.camera_image.copy()

            # Resize to fit current display, preserving square aspect
            base_dim = min(self.display_class.resX, self.display_class.resY)
            if self.zoom_level == 0:
                image_obj = image_obj.resize((base_dim, base_dim))
            elif self.zoom_level == 1:
                # Zoom in moderately: crop center then scale to fit
                image_obj = image_obj.resize((256, 256))
                image_obj = image_obj.crop((64, 64, 192, 192))
                image_obj = image_obj.resize((base_dim, base_dim))
            elif self.zoom_level == 2:
                # Max zoom: crop deeper then scale to fit
                image_obj = image_obj.crop((192, 192, 320, 320))
                image_obj = image_obj.resize((base_dim, base_dim))

            bg_sub = self.config_object.get_option("session.camera_bg_sub", "Half")
            if bg_sub == "Half":
                image_obj = subtract_background(image_obj, percent=0.5)
            elif bg_sub == "Full":
                image_obj = subtract_background(image_obj, percent=1)
            image_obj = image_obj.convert("RGB")
            image_obj = ImageChops.multiply(image_obj, self.colors.red_image)
            image_obj = ImageOps.autocontrast(image_obj)

            gamma_adjust = self.config_object.get_option("session.camera_gamma", "Med")
            if gamma_adjust == "Low":
                image_obj = Image.eval(image_obj, gamma_correct_low)
            elif gamma_adjust == "Medium":
                image_obj = Image.eval(image_obj, gamma_correct_med)
            elif gamma_adjust == "High":
                image_obj = Image.eval(image_obj, gamma_correct_high)

            # Center the image on the screen for larger resolutions
            x_off = int((self.display_class.resX - base_dim) / 2)
            y_off = int((self.display_class.resY - base_dim) / 2)
            self.screen.paste(image_obj, (x_off, y_off))
            self.last_update = last_image_time

            if self.zoom_level > 0:
                zoom_number = self.zoom_level * 2
                # Draw zoom indicator near the bottom dynamically
                zoom_text = _("Zoom x{zoom_number}").format(zoom_number=zoom_number)
                z_x = int(self.display_class.resX * 0.6)
                z_y = self.display_class.resY - self.fonts.bold.height - 2
                self.draw.text(
                    (z_x, z_y),
                    zoom_text,
                    font=self.fonts.bold.font,
                    fill=self.colors.get(128),
                )
            else:
                self.draw_reticle()

        return self.screen_update()

    def key_plus(self):
        self.zoom_level += 1
        if self.zoom_level > 2:
            self.zoom_level = 2

    def key_minus(self):
        self.zoom_level -= 1
        if self.zoom_level < 0:
            self.zoom_level = 0
