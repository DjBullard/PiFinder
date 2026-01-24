#!/usr/bin/python
# -*- coding:utf-8 -*-
# mypy: ignore-errors
"""
This module contains all the UI Module classes

"""

from PiFinder import cat_images
from PiFinder import obslog
from PiFinder.ui.marking_menus import MarkingMenuOption, MarkingMenu
from PiFinder.ui.base import UIModule
from PiFinder.ui.text_menu import UITextMenu

from PiFinder.db.observations_db import ObservationsDatabase


class UILog(UIModule):
    """
    Logging!
    """

    __help_name__ = "log"
    __title__ = "LOG"
    _STAR = ""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.object = self.item_definition["object"]
        self.title = self.object.display_name

        self.fov_list = [1, 0.5, 0.25, 0.125]
        self.fov_index = 0

        # Marking Menu - Just default help for now
        self.marking_menu = MarkingMenu(
            left=MarkingMenuOption(),
            right=MarkingMenuOption(),
            down=MarkingMenuOption(),
        )

        # Used for displaying obsevation counts
        self.observations_db = ObservationsDatabase()

        solution = self.shared_state.solution()
        roll = 0
        if solution:
            roll = solution["Roll"]
        self.object_image = cat_images.get_display_image(
            self.object, "POSS", 1, roll, self.display_class, burn_in=False
        )

        self.menu_index = 1  # Observability

        # conditions and eyepiece menus
        self.conditions_menu = {
            "name": _("Conditions"),
            "class": UITextMenu,
            "select": "single",
            "items": [
                {
                    "name": _("Transparency"),
                    "class": UITextMenu,
                    "select": "single",
                    "config_option": "session.log_transparency",
                    "items": [
                        {
                            # TRANSLATORS: Transparency not available
                            "name": _("NA"),
                            "value": "NA",
                        },
                        {
                            "name": _("Excellent"),
                            "value": "Excellent",
                        },
                        {
                            "name": _("Very Good"),
                            "value": "Very Good",
                        },
                        {
                            "name": _("Good"),
                            "value": "Good",
                        },
                        {
                            "name": _("Fair"),
                            "value": "Fair",
                        },
                        {
                            "name": _("Poor"),
                            "value": "Poor",
                        },
                    ],
                },
                {
                    "name": _("Seeing"),
                    "class": UITextMenu,
                    "select": "single",
                    "config_option": "session.log_seeing",
                    "items": [
                        {
                            # TRANSLATORS: Seeing not available
                            "name": _("NA"),
                            "value": "NA",
                        },
                        {
                            "name": _("Excellent"),
                            "value": "Excellent",
                        },
                        {
                            "name": _("Very Good"),
                            "value": "Very Good",
                        },
                        {
                            "name": _("Good"),
                            "value": "Good",
                        },
                        {
                            "name": _("Fair"),
                            "value": "Fair",
                        },
                        {
                            "name": _("Poor"),
                            "value": "Poor",
                        },
                    ],
                },
            ],
        }

        self.reset_config()

    def draw_stars(self, y_pos, star_count, star_font=None):
        s = getattr(self.display_class, "ui_scale", 1.0)
        # Use provided font or default to large; fonts are already DPI-scaled
        star_font = star_font or self.fonts.large
        left_margin = int(round(20 * s))
        spacing = int(round(star_font.width * 1.1))
        for i in range(5):
            star_color = 255 if star_count > i else 64
            self.draw.text(
                (left_margin + i * spacing, y_pos),
                self._STAR,
                font=star_font.font,
                fill=self.colors.get(star_color),
            )

    def reset_config(self):
        """
        Set log entries to default
        """
        # Log note entries
        self.log_observability = 0
        self.log_appeal = 0

    def update(self, force=True):
        # Clear Screen
        self.clear_screen()

        # paste image
        # self.screen.paste(self.object_image)

        # dim image
        self.draw.rectangle(
            [
                0,
                0,
                self.display_class.resX,
                self.display_class.resY,
            ],
            fill=(0, 0, 0, 100),
        )

        if not self.shared_state.solve_state():
            self.draw.text(
                (0, 20),
                _("No Solve Yet"),
                font=self.fonts.large.font,
                fill=self.colors.get(255),
            )
            return self.screen_update()

        s = getattr(self.display_class, "ui_scale", 1.0)
        pad_small = max(1, int(round(2 * s)))
        label_font = self.fonts.large
        # Slightly larger stars on higher DPI
        if s >= 1.4:
            star_font = self.fonts.bold
        else:
            star_font = self.fonts.large

        # Compact layout dynamically for small screens and distribute spacing
        y_start = self.display_class.titlebar_height + pad_small
        # Ensure room for descenders at bottom (e.g., 'p')
        bottom_margin = max(3, int(round(3 * s)))

        def heights(lf, sf):
            return [
                lf.height,  # SAVE
                lf.height,  # Observability
                sf.height,  # stars
                lf.height,  # Appeal
                sf.height,  # stars
                lf.height,  # Conditions
                lf.height,  # Eyepiece
            ]

        blocks = heights(label_font, star_font)
        gaps = 6
        avail = self.display_class.resY - y_start - bottom_margin

        needed = sum(blocks) + pad_small * gaps
        if needed > avail:
            pad_small = 1
            needed = sum(blocks) + pad_small * gaps
        if needed > avail:
            label_font = self.fonts.base
            star_font = self.fonts.base
            blocks = heights(label_font, star_font)
            needed = sum(blocks) + pad_small * gaps
        if needed > avail:
            pad_small = 0
            needed = sum(blocks) + pad_small * gaps

        # Distribute any remaining slack evenly across gaps
        pads = [pad_small] * gaps
        if needed < avail and gaps > 0:
            extra = avail - needed
            per_gap = extra // gaps
            rem = extra % gaps
            pads = [pad_small + per_gap + (1 if i < rem else 0) for i in range(gaps)]
        # Tighten spacing around star rows specifically
        # gaps order: after SAVE, after Observability, after stars1, after Appeal, after stars2, after Conditions
        for idx in [2, 4]:
            pads[idx] = max(0, pads[idx] - 1)

        y = y_start

        # Target Name
        self.draw.text(
            (10, y),
            _("SAVE Log"),
            font=label_font.font,
            fill=self.colors.get(255),
        )
        if self.menu_index == 0:
            self.draw_menu_pointer(y)
        y += label_font.height + pads[0]

        # Observability
        self.draw.text(
            (10, y),
            _("Observability"),
            font=label_font.font,
            fill=self.colors.get(192),
        )
        if self.menu_index == 1:
            self.draw_menu_pointer(y)
        y += label_font.height + pads[1]
        self.draw_stars(y, self.log_observability, star_font)
        # advance by star row height (tight spacing)
        y += star_font.height + pads[2]

        # Appeal
        self.draw.text(
            (10, y),
            _("Appeal"),
            font=label_font.font,
            fill=self.colors.get(192),
        )
        if self.menu_index == 2:
            self.draw_menu_pointer(y)
        y += label_font.height + pads[3]
        self.draw_stars(y, self.log_appeal, star_font)
        y += star_font.height + pads[4]

        self.draw.text(
            (10, y),
            _("Conditions..."),
            font=label_font.font,
            fill=self.colors.get(192),
        )
        if self.menu_index == 3:
            self.draw_menu_pointer(y)
        y += label_font.height + pads[5]

        self.draw.text(
            (10, y),
            _("Eyepiece..."),
            font=label_font.font,
            fill=self.colors.get(192),
        )
        if self.menu_index == 4:
            self.draw_menu_pointer(y)

        return self.screen_update()

    def draw_menu_pointer(self, horiz_position: int):
        self.draw.text(
            (2, horiz_position),
            self._RIGHT_ARROW,
            font=self.fonts.large.font,
            fill=self.colors.get(255),
        )

    def record_object(self):
        """
        Creates a session if needed
        then records the current target

        _object should be a target like CompositeObject

        These will be jsonified when logging
        """
        # build notes
        log_eyepiece = self.config_object.equipment.active_eyepiece
        if log_eyepiece is None:
            # TRANSLATORS: eyepiece info not available
            log_eyepiece = _("NA")
        else:
            log_eyepiece = f"{log_eyepiece.focal_length_mm}mm {log_eyepiece.name}"

        notes = {
            "schema_ver": 2,
            "transparency": self.config_object.get_option(
                "session.log_transparency", "NA"
            ),
            "seeing": self.config_object.get_option("session.log_seeing", "NA"),
            "eyepiece": log_eyepiece,
            "observability": self.log_observability,
            "appeal": self.log_appeal,
        }
        self._observing_session = obslog.Observation_session(
            self.shared_state, self.__uuid__
        )

        self._observing_session.log_object(
            catalog=self.object.catalog_code,
            sequence=self.object.sequence,
            solution=self.shared_state.solution(),
            notes=notes,
        )
        self.reset_config()

    def key_number(self, number: int):
        """
        Shortcut for stars
        """
        if number <= 5:
            if self.menu_index == 1:
                self.log_observability = number

            if self.menu_index == 2:
                self.log_appeal = number

    def key_right(self):
        """
        Log the logging
        """
        if self.menu_index == 0:
            self.record_object()
            self.message(_("Logged!"))
            self.remove_from_stack()
            return

        if self.menu_index == 1:
            self.log_observability += 1
            if self.log_observability > 5:
                self.log_observability = 0

        if self.menu_index == 2:
            self.log_appeal += 1
            if self.log_appeal > 5:
                self.log_appeal = 0

        if self.menu_index == 3:
            self.add_to_stack(self.conditions_menu)

        if self.menu_index == 4:
            self.jump_to_label("select_eyepiece")

    def cycle_display_mode(self):
        """
        Cycle through available display modes
        for a module.  Invoked when the square
        key is pressed
        """
        pass

    def key_down(self):
        self.menu_index += 1
        if self.menu_index > 4:
            self.menu_index = 4

    def key_up(self):
        self.menu_index -= 1
        if self.menu_index < 0:
            self.menu_index = 0
