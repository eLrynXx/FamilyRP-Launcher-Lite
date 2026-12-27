# FamilyRP Launcher (Propuesta Ligera)

Propuesta de cliente ligero desarrollada en **Python (Tkinter + Pillow)** para **FamilyRP** (`play.familyrp.es`), enfocada en ofrecer una interfaz moderna con cristal translúcido, consumo nulo en reposo (`0% CPU`) y herramientas útiles para el día a día de los jugadores.

> \*\*Nota para el equipo de FamilyRP:\*\* Este proyecto es una contribución comunitaria abierta para que los desarrolladores del servidor puedan revisar el código libremente, integrarle su sistema de autenticación / bypass de LaLiga si lo desean y distribuir el ejecutable compilado directamente desde su propia web oficial. Las marcas, ilustraciones y logotipos pertenecen a \*\*FamilyRP\*\*.

## Comparativa de rendimiento

|Métrica (en reposo)|Versión Original|Esta versión (Python)|
|-|:-:|:-:|
|**Uso de CPU**|\~8,4 %|**0 %**|
|**Memoria RAM**|\~300+ MB|**\~46 MB**|
|**Tamaño ejecutable**|98,5 MB|**23 MB** (archivo único)|

## Funciones incluidas

* **Conexión directa:** Abre Steam automáticamente si está cerrado y lanza FiveM directo hacia `play.familyrp.es`.
* **Aforo en tiempo real y aviso de hueco:** Muestra los jugadores en línea y permite activar una alerta sonora cuando se libera una plaza.
* **Gestor de reinicios programados:** Cuenta atrás convertida automáticamente a la hora local y país del jugador (`04:00`, `12:00` y `20:00` hora peninsular), avisos sonoros configurables y reconexión automática opcional tras el reinicio.
* **Diagnóstico y mantenimiento:** Selector de ruta de `FiveM.exe`, acceso rápido a logs, copia de diagnóstico en un clic y limpieza segura de caché.
* **Segundo plano sin consumo:** Minimizado a la bandeja del sistema o cierre automático al abrir FiveM.

## Compilación del ejecutable (`.exe`)

```bash
pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconsole --onefile --icon "icono.ico" --add-data "fondo.png;." --add-data "logo.png;." --add-data "\*.wav;." --add-data "\*.ttf;." --name "FamilyRP-Launcher" launcher.py
```

