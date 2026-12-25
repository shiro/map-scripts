import random
from .util import *
from .general import *
from typing import *
from .common import *
from . import bank


def recycle(color, **kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    open_bank(**kwargs)
    if color == "yellow":
        bank.search_inventory("silver-fed", header_pos=pos)
    else:
        bank.search_inventory("Runecrafter", header_pos=pos)
    move_mouse(*offset(pos, (120, 200)))
    sleep(0.1)
    right_click()
    sleep(0.5)
    if color == "yellow":
        move_mouse_rel(40, 140)
    else:
        move_mouse_rel(40, 110)
    sleep(0.5)
    # click the "Salvage <color>" button in the action list
    left_click()
    sleep(0.5)
    # click the "accept" button in the modal
    accept_button_pos = find_subimage(img_salvage_popup_accept_button, hover=True)
    # if no modal: nothing to salvage
    if accept_button_pos == None:
        return
    left_click()
    sleep(0.5)


def wait_until_money_doesnt_change(**kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    open_bank(**kwargs)
    money_area_pos = (offset(pos, (260, 1088)), offset(pos, (455, 1105)))
    update()
    money_total_slice = slice_img(get_screenshot(), *money_area_pos)
    while True:
        sleep(1)
        update()
        tmp = slice_img(get_screenshot(), *money_area_pos)
        delta = diff_images(money_total_slice, tmp)
        money_total_slice = tmp
        if delta < 8:
            break


def open_bank(**kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    move_mouse(*offset(pos, (10, 260)))
    left_click()
    sleep(0.5)


def search_crafting(name: str, **kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    move_mouse(*offset(pos, (250, 90)))
    left_click()
    sleep(0.2)
    clear_input()
    type_text(name)


def craft_all(name, y_offset, **kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    search_crafting(name, header_pos=pos)
    move_mouse(*offset(pos, (250, y_offset)))
    left_click()
    sleep(0.5)
    if not has_craft_requirements(**kwargs):
        return
    # click "craft all" button
    move_mouse(*offset(pos, (1050, 865)))
    sleep(0.2)
    left_click()
    while has_craft_requirements(**kwargs):
        sleep(1)
        left_click()
    sleep(0.5)


def get_from_bank(**kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    a, b = get_bank_slice(pos)
    update()
    slice = slice_img(get_screenshot(), a, b)
    pos = find_subimage(img_green, slice=slice)
    if pos == None:
        raise RuntimeError()
    pos = offset(pos, a)
    move_mouse(*pos)
    sleep(0.3)
    double_click()


def use_from_inventory(**kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    a = offset(pos, (70, 130))
    b = offset(pos, (480, 1100))
    update()
    slice = slice_img(get_screenshot(), a, b)
    pos = find_subimage(img_green, slice=slice)
    if pos == None:
        raise RuntimeError()
    pos = offset(pos, a)
    move_mouse(*pos)
    right_click()
    sleep(0.5)
    move_mouse_rel(40, 220)
    sleep(0.5)
    left_click()


def has_craft_requirements(**kwargs):
    pos = cast(Pos, kwargs.get("header_pos"))
    update()
    slice = slice_img(
        get_screenshot(), offset(pos, (820, 395)), offset(pos, (890, 410))
    )
    blue_channel_average = slice[:, :, 0].mean()
    return blue_channel_average > 50


def stash_all_unidents(**kwargs):
    header_pos = cast(Pos, kwargs.get("header_pos"))
    a, b = get_inventory_slice(header_pos)

    bank.search_inventory("Unidentified Gear", header_pos=header_pos)

    while True:
        found = False
        sleep(1)
        update()
        slice = slice_img(get_screenshot(), a, b)
        for i, img in enumerate([img_yellow, img_blue, img_green]):
            pos = find_subimage(img, slice=slice)
            if pos == None:
                continue
            found = True
            pos = offset(pos, a)
            move_mouse(*pos)
            sleep(0.5)
            if i == 0:  # yellow
                right_click()
                sleep(0.5)
                move_mouse_rel(40, 230)
                sleep(0.5)
                left_click()
            else:
                double_click()
            move_mouse(0, 0)
        if not found:
            break


def green_unindentified_loop():
    loop_counter = random.randint(1, 10)
    try:
        header_pos = get_crafting_header()
        open_bank(header_pos=header_pos)
        stash_all_unidents(header_pos=header_pos)

        while True:
            sleep(1)
            header_pos = get_crafting_header()

            open_bank(header_pos=header_pos)
            bank.search_bank("Unidentified Gear", header_pos=header_pos)

            # make sure it's still open
            header_pos = get_crafting_header()

            # stop when no more in bank
            try:
                get_from_bank(header_pos=header_pos)
            except Exception:
                break

            sleep(0.3)
            bank.search_inventory("Unidentified Gear", header_pos=header_pos)
            sleep(0.3)

            start_time = time.time()
            use_from_inventory(header_pos=header_pos)
            open_crafting(header_pos=header_pos)

            if loop_counter % 2 == 0:
                craft_all("Mithril Ingot", 430, header_pos=header_pos)
            else:
                craft_all("mote", 185, header_pos=header_pos)

            # sleep 15s from start
            sleep(max(0, 15 - (time.time() - start_time)))

            header_pos = get_crafting_header()
            recycle("green", header_pos=header_pos)
            open_crafting(header_pos=header_pos)

            if loop_counter % 3 == 0:
                craft_all("Essence of Luck", 245, header_pos=header_pos)
            elif loop_counter % 3 == 1:
                craft_all("Essence of Luck", 185, header_pos=header_pos)
            else:
                craft_all("Essence of Luck", 245, header_pos=header_pos)
                # craft_all("Essence of Luck", 215, header_pos=header_pos)

            wait_until_money_doesnt_change(header_pos=header_pos)

            header_pos = get_crafting_header()
            recycle("yellow", header_pos=header_pos)
            open_crafting(header_pos=header_pos)
            craft_all("Elder Wood Plank", 510, header_pos=header_pos)
            header_pos = get_crafting_header()
            wait_until_money_doesnt_change(header_pos=header_pos)

            loop_counter += 1

        notify("done")
    except Exception as e:
        log.error("unidentified loop aborted: %s", e)
        notify("aborted")
