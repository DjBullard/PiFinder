#!/usr/bin/python
# -*- coding:utf-8 -*-
"""
This module contains all the UI Module classes

"""

import logging
from typing import TYPE_CHECKING, Any
from PiFinder import state_utils
from PiFinder.ui.base import UIModule
from PiFinder.locations import Location
from PiFinder.ui.marking_menus import MarkingMenuOption, MarkingMenu
from PiFinder.ui.textentry import UITextEntry

logger = logging.getLogger("GPS.status")

if TYPE_CHECKING:

    def _(a) -> Any:
        return a


class UIGPSStatus(UIModule):
    """
    UI for seeing GPS status
    """

    __title__ = "GPS"
    _lock_type_dict = {
        0: _(
            "Limited"
        ),  # TRANSLATORS: there's no GPS lock but we accept the position due to low enough error value
        1: _("Basic"),  # TRANSLATORS: coarse GPS fix, does this happen?
        2: _("Accurate"),  # TRANSLATORS: GPS 2D Fix
        3: _("Precise"),  # TRANSLATORS: GPS 3D Fix
    }
    _display_mode_list = ["large", "detailed"]

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)

        # Marking menu definition
        self.marking_menu = MarkingMenu(
            left=MarkingMenuOption(
                label=_("Save"), callback=self.mm_save_location, enabled=True
            ),
            right=MarkingMenuOption(
                label=_("Lock"),
                callback=self.mm_lock_location,
                enabled=True,  # TRANSLATORS GPS Context menu: lock position
            ),
            up=MarkingMenuOption(),  # Empty option
            down=MarkingMenuOption(),  # Empty option
        )

    def _send_fix_message(self, gps_reading, source):
        """Helper to send fix message to GPS queue"""
        self.command_queues["gps"].put(
            (
                "fix",
                {
                    "lat": gps_reading.lat,
                    "lon": gps_reading.lon,
                    "altitude": gps_reading.altitude,
                    "source": source,
                    "lock": True,
                    "lock_type": gps_reading.lock_type,
                    "error_in_m": gps_reading.error_in_m,
                },
            )
        )

    def mm_save_location(self, marking_menu, menu_item):
        """Save current location to the locations config"""
        gps_reading = self.shared_state.location()

        # Create text entry definition for location name
        item_definition = {
            "name": _("Location Name"),
            "class": UITextEntry,
            "callback": lambda name: self._save_location_with_name(name, gps_reading),
            "initial_text": _("Loc {number}").format(
                number=len(self.config_object.locations.locations) + 1
            ),  # TRANSLATORS: Default location name
            "mode": "text_entry",  # This will be passed through item_definition
        }

        # Add text entry to UI stack
        self.add_to_stack(item_definition)
        return True

    def _save_location_with_name(self, name: str, gps_reading):
        """Callback for text entry - saves location with provided name and sets as current location"""
        # Create new Location object from GPS reading
        new_location = Location(
            name=name,
            latitude=gps_reading.lat,
            longitude=gps_reading.lon,
            height=gps_reading.altitude,
            error_in_m=gps_reading.error_in_m,
            source=gps_reading.source,
        )

        # Add to locations config
        self.config_object.locations.add_location(new_location)
        self.config_object.save_locations()

        # Set as current location
        self._send_fix_message(gps_reading, f"Saved: {name}")

        # Show confirmation message
        self.message(_("Location saved"), timeout=2)

    def mm_lock_location(self, marking_menu, menu_item):
        """Lock to current location"""
        gps_reading = self.shared_state.location()

        # Set current location
        self._send_fix_message(gps_reading, "GPS")

        # Show confirmation message
        self.message(_("Location locked"), timeout=2)  # TRANSLATORS Location was stored
        return True

    def _get_error_string(self, error: float) -> str:
        if error > 1000:
            return _("{error:.1f} km").format(
                error=error / 1000
            )  # TRANSLATORS: Positional Error in km
        else:
            return _("{error:.0f} m").format(
                error=error
            )  # TRANSLATORS: Positional Error in m

    def active(self):
        self.command_queues["camera"].put("stop")

    def inactive(self):
        self.command_queues["camera"].put("start")

    def update(self, force=False):
        state_utils.sleep_for_framerate(self.shared_state)
        self.clear_screen()
        is_small = self.display_class.resY <= 128
        pad = max(1, int((1 if is_small else 2) * self.display_class.ui_scale))
        draw_pos = self.display_class.titlebar_height + pad
        location = self.shared_state.location()
        sats = self.shared_state.sats()
        if sats is None:
            sats = (0, 0)

        # Choose header font sizes depending on screen height
        header_font_obj = self.fonts.bold if is_small else self.fonts.large
        header_font = header_font_obj.font
        header_height = header_font_obj.height

        # Status message
        if location.lock_type and location.lock_type > 1:
            self.draw.text(
                (20, draw_pos),
                _("GPS Locked"),
                font=header_font,
                fill=self.colors.get(255),
            )
        else:
            self.draw.text(
                (5, draw_pos),
                _("Lock boost on"),
                font=header_font,
                fill=self.colors.get(255),
            )
        draw_pos += header_height + pad
        if self.display_mode == "large":
            if location.lock_type and location.lock_type > 1:
                self.draw.text(
                    (25, draw_pos),
                    _("You are ready"),  # TRANSLATORS: GPS Locked message Part 1/2
                    font=self.fonts.base.font,
                    fill=self.colors.get(192),
                )
                draw_pos += self.fonts.base.height + pad
                self.draw.text(
                    (35, draw_pos),
                    _("to observe!"),  # TRANSLATORS: GPS Locked message Part 2/2
                    font=self.fonts.base.font,
                    fill=self.colors.get(192),
                )
                draw_pos += self.fonts.base.height + pad
            else:
                self.draw.text(
                    (5, draw_pos),
                    _(
                        "Stay on this screen"
                    ),  # TRANSLATORS: GPS Not locked message Part 1/2
                    font=self.fonts.base.font,
                    fill=self.colors.get(192),
                )
                draw_pos += self.fonts.base.height + pad
                self.draw.text(
                    (10, draw_pos),
                    _(
                        "for quicker lock"
                    ),  # TRANSLATORS: GPS Not locked message Part 2/2
                    font=self.fonts.base.font,
                    fill=self.colors.get(192),
                )
                draw_pos += self.fonts.base.height + pad

            # Lock status
            self.draw.text(
                (10, draw_pos),
                _("Lock Type:"),  # TRANSLATORS: GPS Lock type
                font=self.fonts.bold.font,
                fill=self.colors.get(128),
            )
            draw_pos += self.fonts.bold.height + pad
            self.draw.text(
                (10, draw_pos),
                _("None")
                if not location.lock
                else _(
                    self._lock_type_dict[location.lock_type]
                ),  # TRANSLATORS: GPS Lock Type
                font=header_font,
                fill=self.colors.get(255),
            )
            draw_pos += header_height + pad

            # Satellite info
            self.draw.text(
                (10, draw_pos),
                _("Sats seen/used:"),
                font=self.fonts.bold.font,
                fill=self.colors.get(128),
            )
            draw_pos += self.fonts.bold.height + pad

            # Satellite info
            self.draw.text(
                (10, draw_pos),
                f"{sats[0]}/{sats[1]}",
                font=(self.fonts.base.font if is_small else header_font),
                fill=self.colors.get(192),
            )
            # Bottom hint, avoid overlapping the sats line on small displays
            bottom_hint_y = self.display_class.resY - self.fonts.base.height - pad
            sats_line_bottom = draw_pos + self.fonts.large.height + pad
            if bottom_hint_y < sats_line_bottom + pad:
                # Not enough room below: place hint above the sats label and sats line
                above_label_gap = self.fonts.bold.height + self.fonts.base.height + pad
                bottom_hint_y = max(
                    self.display_class.titlebar_height + pad,
                    draw_pos - above_label_gap,
                )

            self.draw.text(
                (15, bottom_hint_y),
                _("{square} Toggle Details").format(square=self._SQUARE_),
                font=self.fonts.base.font,
                fill=self.colors.get(255),
            )

        if self.display_mode == "detailed":
            # Use base font for all details; minimal DPI padding for tight layout
            detail_font_obj = self.fonts.base
            detail_font = detail_font_obj.font
            detail_height = detail_font_obj.height
            line_pad = max(1, int(self.display_class.ui_scale))
            # Satellite info
            self.draw.text(
                (0, draw_pos),
                _("Sats seen/used: {sats_seen}/{sats_used}").format(
                    sats_seen=sats[0], sats_used=sats[1]
                ),
                font=detail_font,
                fill=self.colors.get(128),
            )
            draw_pos += detail_height + line_pad

            # Error display
            self.draw.text(
                (0, draw_pos),
                _("Error: {error}").format(
                    error=self._get_error_string(location.error_in_m)
                ),  # TRANSLATORS: GPS uncertainty
                font=detail_font,
                fill=self.colors.get(128),
            )
            draw_pos += detail_height + line_pad

            # Lock status
            self.draw.text(
                (0, draw_pos),
                _("Lock:  {locktype}").format(
                    locktype=_("No")
                    if not location.lock
                    else _(self._lock_type_dict[location.lock_type])
                ),
                font=detail_font,
                fill=self.colors.get(255),
            )
            draw_pos += detail_height + line_pad

            # Position data if locked
            self.draw.text(
                (0, draw_pos),
                _("Lat:   {latitude:.5f}").format(latitude=location.lat),
                font=detail_font,
                fill=self.colors.get(128),
            )
            draw_pos += detail_height + line_pad

            self.draw.text(
                (0, draw_pos),
                _("Lon:   {longitude:.5f}").format(longitude=location.lon),
                font=detail_font,
                fill=self.colors.get(128),
            )
            draw_pos += detail_height + line_pad

            self.draw.text(
                (0, draw_pos),
                _("Alt:   {altitude:.1f} m").format(altitude=location.altitude),
                font=detail_font,
                fill=self.colors.get(128),
            )
            draw_pos += detail_height + line_pad

            time = self.shared_state.local_datetime()
            # Prefer flow layout; only bottom-anchor if overflow would occur
            needed = detail_height * 2 + line_pad
            available = self.display_class.resY - pad - draw_pos
            if available >= needed:
                time_y = draw_pos
                from_y = time_y + detail_height + line_pad
            else:
                bottom_margin = max(2, int(self.display_class.ui_scale))
                time_y = (
                    self.display_class.resY - (2 * detail_height) - (2 * bottom_margin)
                )
                from_y = self.display_class.resY - detail_height - bottom_margin

            self.draw.text(
                (0, time_y),
                _("Time:  {time}").format(
                    time=time.strftime("%H:%M:%S") if time else "---"
                ),
                font=detail_font,
                fill=self.colors.get(128),
            )
            self.draw.text(
                (0, from_y),
                _("From:  {location_source}").format(location_source=location.source),
                font=detail_font,
                fill=self.colors.get(128),
            )
        return self.screen_update()
