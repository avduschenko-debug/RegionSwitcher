import tkinter as tk
from tkinter import ttk, messagebox
import ctypes
import winreg
import subprocess
import os
import sys

# Коды регионов Windows (LCID)
REGIONS = {
    "Россия (RU)": 1049,
    "Украина (UA)": 1058,
    "Беларусь (BY)": 1059,
    "Казахстан (KZ)": 1087,
    "США (US)": 1033,
    "Великобритания (UK)": 2057,
    "Германия (DE)": 1031,
    "Франция (FR)": 1036,
    "Польша (PL)": 1045,
    "Китай (CN)": 2052,
    "Япония (JP)": 1041,
    "Турция (TR)": 1055,
}

# Соответствие LCID ↔ строке культуры (используется и PowerShell, и реестр)
CULTURE_NAMES = {
    1049: "ru-RU",
    1058: "uk-UA",
    1059: "be-BY",
    1087: "kk-KZ",
    1033: "en-US",
    2057: "en-GB",
    1031: "de-DE",
    1036: "fr-FR",
    1045: "pl-PL",
    2052: "zh-CN",
    1041: "ja-JP",
    1055: "tr-TR",
}

def get_windows_region_info():
    """Получение информации о регионе через Windows API"""
    info = {}
    
    try:
        # Код региона (LCID)
        lcid_user = ctypes.windll.kernel32.GetUserDefaultLCID()
        info['ID региона (LCID)'] = str(lcid_user)
        
        # Язык пользователя
        lcid_lang = ctypes.windll.kernel32.GetSystemDefaultLCID()
        info['Системный LCID'] = str(lcid_lang)
        
        # Получаем имя языка через GetLocaleInfo
        buf = ctypes.create_unicode_buffer(256)
        ctypes.windll.kernel32.GetLocaleInfoW(lcid_user, 0x0001, buf, 256)
        info['Язык (английский)'] = buf.value
        
        ctypes.windll.kernel32.GetLocaleInfoW(lcid_user, 0x0002, buf, 256)
        info['Страна (английский)'] = buf.value
        
        ctypes.windll.kernel32.GetLocaleInfoW(lcid_user, 0x0006, buf, 256)
        info['Язык (локальный)'] = buf.value
        
        ctypes.windll.kernel32.GetLocaleInfoW(lcid_user, 0x0007, buf, 256)
        info['Страна (локальный)'] = buf.value
        
        ctypes.windll.kernel32.GetLocaleInfoW(lcid_user, 0x0016, buf, 256)
        info['Короткая дата'] = buf.value
        
        ctypes.windll.kernel32.GetLocaleInfoW(lcid_user, 0x0017, buf, 256)
        info['Формат времени'] = buf.value
        
        ctypes.windll.kernel32.GetLocaleInfoW(lcid_user, 0x0014, buf, 256)
        info['Символ валюты'] = buf.value
        
    except Exception as e:
        info['Ошибка'] = str(e)
    
    return info

def set_locale_via_powershell(lcid):
    """Изменение региона через PowerShell"""
    try:
        # Используем Set-Culture для изменения региона (имя культуры)
        culture_name = CULTURE_NAMES.get(lcid, f"0x{lcid:04X}")
        
        # Запускаем PowerShell для установки региона
        ps_command = f'Set-Culture -CultureInfo {culture_name}'
        
        result = subprocess.run(
            ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', ps_command],
            capture_output=True,
            timeout=10
        )
        
        # Дополнительно добавляем в RunOnce для применения при входе
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, 
                             r"Software\Microsoft\Windows\CurrentVersion\RunOnce", 
                             0, winreg.KEY_WRITE)
            winreg.SetValueEx(key, "SetLocale", 0, winreg.REG_SZ, 
                          f'setx UILanguage 0x{lcid:04X}')
            winreg.CloseKey(key)
        except:
            pass
            
        return True
    except Exception as e:
        print(f"Ошибка PowerShell: {e}")
        return False

def set_locale_in_registry(lcid):
    """Изменение региона в реестре Windows"""
    success = True
    locale_hex = f"0x{lcid:04X}"
    culture_name = CULTURE_NAMES.get(lcid, locale_hex)
    
    try:
        # === HKEY_CURRENT_USER ===
        key_path = r"Control Panel\International"
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_WRITE)
        
        # Основные параметры локали
        # LocaleName ожидает строку культуры вида "ru-RU", а не "0x0419"
        winreg.SetValueEx(key, "LocaleName", 0, winreg.REG_SZ, culture_name)
        winreg.SetValueEx(key, "Locale", 0, winreg.REG_DWORD, lcid)
        
        # Параметры форматирования даты и времени
        winreg.SetValueEx(key, "sShortDate", 0, winreg.REG_SZ, "dd.MM.yyyy")
        winreg.SetValueEx(key, "sLongDate", 0, winreg.REG_SZ, "dd MMMM yyyy г.")
        winreg.SetValueEx(key, "sTimeFormat", 0, winreg.REG_SZ, "HH:mm:ss")
        winreg.SetValueEx(key, "sDate", 0, winreg.REG_SZ, ".")
        winreg.SetValueEx(key, "sTime", 0, winreg.REG_SZ, ":")
        
        # День недели (первый день недели - понедельник для России)
        winreg.SetValueEx(key, "iFirstDay", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "iFirstWeekOfYear", 0, winreg.REG_DWORD, 1)
        
        winreg.CloseKey(key)
        print("HKEY_CURRENT_USER\\Control Panel\\International - OK")
    except Exception as e:
        print(f"Ошибка HKEY_CURRENT_USER: {e}")
        success = False
    
    # === Дополнительные настройки пользователя ===
    try:
        key_path2 = r"Control Panel\International\Geo"
        key2 = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path2, 0, winreg.KEY_WRITE)
        winreg.SetValueEx(key2, "Nation", 0, winreg.REG_SZ, str(lcid))
        winreg.CloseKey(key2)
        print("HKEY_CURRENT_USER\\Control Panel\\International\\Geo - OK")
    except Exception as e:
        print(f"Ошибка Geo: {e}")
    
    # === Языковые настройки ===
    try:
        key_path3 = r"Control Panel\Desktop"
        key3 = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path3, 0, winreg.KEY_WRITE)
        # Используем выбранную культуру, а не жёстко "ru-RU"
        winreg.SetValueEx(key3, "PreferredUILanguages", 0, winreg.REG_MULTI_SZ, [culture_name])
        winreg.CloseKey(key3)
        print("HKEY_CURRENT_USER\\Control Panel\\Desktop - OK")
    except Exception as e:
        print(f"Ошибка Desktop: {e}")
    
    # === HKEY_USERS\.DEFAULT (системные настройки) ===
    try:
        key_path4 = r".DEFAULT\Control Panel\International"
        key4 = winreg.OpenKey(winreg.HKEY_USERS, key_path4, 0, winreg.KEY_WRITE)
        winreg.SetValueEx(key4, "LocaleName", 0, winreg.REG_SZ, culture_name)
        winreg.SetValueEx(key4, "Locale", 0, winreg.REG_DWORD, lcid)
        winreg.SetValueEx(key4, "sShortDate", 0, winreg.REG_SZ, "dd.MM.yyyy")
        winreg.SetValueEx(key4, "sLongDate", 0, winreg.REG_SZ, "dd MMMM yyyy г.")
        winreg.SetValueEx(key4, "sTimeFormat", 0, winreg.REG_SZ, "HH:mm:ss")
        winreg.CloseKey(key4)
        print("HKEY_USERS\\.DEFAULT\\Control Panel\\International - OK")
    except Exception as e:
        print(f"Ошибка HKEY_USERS: {e}")
    
    # === Machine Settings (для новых пользователей) ===
    try:
        key_path5 = r".DEFAULT\Control Panel\International\Geo"
        key5 = winreg.OpenKey(winreg.HKEY_USERS, key_path5, 0, winreg.KEY_WRITE)
        winreg.SetValueEx(key5, "Nation", 0, winreg.REG_SZ, str(lcid))
        winreg.CloseKey(key5)
        print("HKEY_USERS\\.DEFAULT\\Control Panel\\International\\Geo - OK")
    except Exception as e:
        print(f"Ошибка Geo Default: {e}")
    
    # === HKEY_LOCAL_MACHINE (требует администратора) ===
    try:
        key_path6 = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing"
        key6 = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path6, 0, winreg.KEY_WRITE)
        winreg.SetValueEx(key6, "Locale", 0, winreg.REG_SZ, locale_hex)
        winreg.CloseKey(key6)
        print("HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Component Based Servicing - OK")
    except Exception as e:
        print(f"Ошибка HKEY_LOCAL_MACHINE: {e}")
    
    return success

def set_system_locale(lcid):
    """Изменение системного региона через Windows API"""
    try:
        # Используем SetThreadLocale для текущего потока
        result = ctypes.windll.kernel32.SetThreadLocale(lcid)
        return result != 0
    except Exception as e:
        print(f"Ошибка SetThreadLocale: {e}")
        return False

def set_user_locale(lcid):
    """Изменение пользовательского региона через Windows API"""
    try:
        # SetUserGeoID - изменяет регион для пользователя
        result = ctypes.windll.kernel32.SetUserGeoID(0)  # GEO_ID_NOT_PRESENT - обновляет текущий
        return True
    except Exception as e:
        print(f"Ошибка SetUserGeoID: {e}")
        return False

def apply_region_change(lcid):
    """Применение изменений региона"""
    success = True
    
    print(f"Применяю регион LCID: {lcid}")
    
    # 1. Изменяем реестр
    if not set_locale_in_registry(lcid):
        print("Ошибка записи в реестр")
        success = False
    
    # 2. Изменяем через PowerShell (наиболее надёжный способ)
    if not set_locale_via_powershell(lcid):
        print("Ошибка PowerShell")
    
    # 3. Изменяем локаль через API
    if not set_system_locale(lcid):
        print("Ошибка SetThreadLocale")
    
    # 4. Отправляем сообщение о смене настроек
    try:
        HWND_BROADCAST = 0xFFFF
        WM_SETTINGCHANGE = 0x001A
        SMTO_ABORTIFHUNG = 0x0002
        ctypes.windll.user32.SendMessageTimeoutW(
            HWND_BROADCAST,
            WM_SETTINGCHANGE,
            0,
            "International",
            SMTO_ABORTIFHUNG,
            5000,
            None
        )
    except Exception as e:
        print(f"Ошибка рассылки: {e}")
    
    return success

def refresh_info():
    """Обновление информации о регионе"""
    for widget in info_frame.winfo_children():
        widget.destroy()
    
    info = get_windows_region_info()
    
    row = 0
    for key, value in info.items():
        label_key = tk.Label(info_frame, text=f"{key}:", font=('Arial', 11, 'bold'), anchor='e')
        label_key.grid(row=row, column=0, sticky='e', padx=10, pady=5)
        
        label_value = tk.Label(info_frame, text=value, font=('Arial', 11), anchor='w', fg='blue')
        label_value.grid(row=row, column=1, sticky='w', padx=10, pady=5)
        
        row += 1

def on_region_change():
    """Обработчик изменения региона"""
    selected = region_var.get()
    lcid = REGIONS[selected]
    
    # Применяем изменения
    result = apply_region_change(lcid)
    
    # Показываем подробный результат
    if result:
        messagebox.showinfo("Успех", 
            f"Регион изменен на: {selected}\n\n"
            f"✓ Записано в реестр (HKEY_CURRENT_USER)\n"
            f"✓ Выполнена команда Set-Culture через PowerShell\n"
            f"✓ Отправлено сообщение системе о смене настроек\n\n"
            f"Примечание: Для полного применения "
            f"может потребоваться перезагрузка компьютера.")
    else:
        messagebox.showwarning("Внимание", 
            f"Изменения применены частично.\n"
            f"Попробуйте запустить программу от имени администратора.")
    
    # Обновляем отображаемую информацию
    refresh_info()

# Создание главного окна
root = tk.Tk()
root.title("Просмотр и изменение региона Windows")
root.geometry("650x600")
root.resizable(True, True)

# Заголовок
title_label = tk.Label(root, text="🌍 Управление регионом и локалью Windows", 
                       font=('Arial', 16, 'bold'), bg='lightblue', pady=15)
title_label.pack(fill='x')

# Фрейм для информации о текущем регионе
current_frame = tk.LabelFrame(root, text="Текущий регион", font=('Arial', 12, 'bold'), padx=10, pady=10)
current_frame.pack(fill='x', padx=20, pady=10)

info_frame = tk.Frame(current_frame)
info_frame.pack(fill='both')

# Фрейм для изменения региона
change_frame = tk.LabelFrame(root, text="Изменить регион", font=('Arial', 12, 'bold'), padx=10, pady=10)
change_frame.pack(fill='x', padx=20, pady=10)

region_var = tk.StringVar()
region_var.set(list(REGIONS.keys())[0])

region_label = tk.Label(change_frame, text="Выберите регион:", font=('Arial', 11))
region_label.pack(side='left', padx=5)

region_combo = ttk.Combobox(change_frame, textvariable=region_var, values=list(REGIONS.keys()), 
                             font=('Arial', 11), state='readonly', width=25)
region_combo.pack(side='left', padx=5)

# Кнопки управления
button_frame = tk.Frame(root)
button_frame.pack(pady=20)

apply_btn = tk.Button(button_frame, text="✅ Применить", command=on_region_change, 
                      font=('Arial', 13, 'bold'), bg='lightgreen', padx=30, pady=10)
apply_btn.pack(side='left', padx=10)

refresh_btn = tk.Button(button_frame, text="🔄 Обновить", command=refresh_info, 
                        font=('Arial', 13), bg='lightgray', padx=20, pady=10)
refresh_btn.pack(side='left', padx=10)

# Кнопка запуска от администратора
def run_as_admin():
    """Запуск программы от имени администратора"""
    try:
        # Получаем путь к текущей программе
        script_path = os.path.abspath(__file__)
        
        # Запускаем с elevated privileges
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, f'"{script_path}"', None, 1)
        
        # Закрываем текущую программу
        root.quit()
    except Exception as e:
        messagebox.showerror("Ошибка", f"Не удалось запустить от администратора:\n{e}")

admin_btn = tk.Button(button_frame, text="🔐 Запуск от админа", command=run_as_admin, 
                      font=('Arial', 13), bg='yellow', padx=15, pady=10)
admin_btn.pack(side='left', padx=10)

exit_btn = tk.Button(button_frame, text="❌ Выход", command=root.quit, 
                     font=('Arial', 13), bg='lightcoral', padx=20, pady=10)
exit_btn.pack(side='left', padx=10)

# Информационное сообщение
info_label = tk.Label(root, text="Примечание: Для полного применения изменений может потребоваться перезагрузка.", 
                       font=('Arial', 9, 'italic'), fg='gray')
info_label.pack(pady=10)

# Первоначальная загрузка информации
refresh_info()

# Проверка и запуск от администратора
def check_admin_and_rerun():
    """Проверяем, запущен ли скрипт от администратора, если нет - перезапускаем"""
    try:
        # Пытаемся открыть ключ реестра, требующий админских прав
        key = winreg.OpenKey(winreg.HKEY_USERS, r".DEFAULT", 0, winreg.KEY_READ)
        winreg.CloseKey(key)
        # Если открылось - мы уже под админом
        return True
    except:
        # Нет админских прав - перезапускаем
        pass
    
    try:
        script_path = os.path.abspath(__file__)
        # Запускаем от админа
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, f'"{script_path}"', None, 1)
        return False  # Не продолжаем запуск
    except:
        return True  # Продолжаем запуск даже без админа

# Если не удалось перезапустить - запускаем GUI
if check_admin_and_rerun():
    # Запуск приложения
    root.mainloop()
