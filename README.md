# Conversor de formatos

Convierte audio, vídeo e imágenes entre formatos en Windows, de forma local y gratuita. Por ejemplo: OPUS a MP3, MOV a MP4, WEBP a PNG o WAV a FLAC. También extrae el audio de un vídeo y comprime archivos a un tamaño máximo.

**Versión 2.7.6** · Creado por [danigraphic](https://www.instagram.com/danigraphic/) · Licencia MIT

## Qué hace

- Convierte uno o varios archivos a la vez: arrastra y suelta o usa «Añadir».
- Lee cada archivo y propone por defecto su misma calidad; la opción más compatible lleva «(Recomendado)».
- Solo muestra los ajustes que tienen sentido para el formato elegido (calidad, resolución, fotogramas, bitrate, frecuencia, canales…).
- Cada archivo tiene sus propios ajustes y «Convertir» convierte el archivo abierto; con «Aplicar cambios a toda la lista», los cambios y la conversión afectan a toda la lista.
- El progreso de cada archivo aparece debajo de él, y el general, abajo. El botón «Cómo usar» lo explica en pocos pasos.
- Vista previa con reproductor para vídeo y audio, y visor de imágenes.
- Comprimir a un tamaño máximo (KB, MB o GB), aceleración con tarjeta gráfica NVIDIA y quitar metadatos, en la pestaña Avanzado.
- Tema claro, oscuro o el del sistema.

## Requisitos

- **Windows 11** de 64 bits. En Windows 10 no se ha probado todavía.
- Conexión a internet solo durante la instalación.
- No hace falta instalar nada a mano: el instalador se encarga de Python, las librerías y FFmpeg.

## Instalación

1. Descarga `Conversor.v2.7.6.zip` desde la página de Releases de este repositorio.
2. Extrae el zip en una carpeta fija (por ejemplo, `Documentos\Apps`), no en Descargas.
3. Entra en la carpeta `Conversor` y haz doble clic en `instalar.bat`.
4. Cuando termine, abre la app desde el escritorio o desde el menú Inicio.

Los pasos detallados, los avisos de Windows y cómo desinstalarla están en `COMO INSTALAR.txt`.

## Problemas habituales

- **«FFmpeg no encontrado»**: cierra sesión o reinicia el PC y vuelve a ejecutar `instalar.bat`.
- **Has movido la carpeta**: vuelve a ejecutar `instalar.bat` y se actualizan las rutas y los accesos directos.
- **Un archivo sale como «Error»**: haz clic derecho sobre él › «Ver detalle» para ver el motivo.
- **No abras `conversor.py` con doble clic**: ábrela siempre desde su acceso directo.

## Privacidad

- La app **no se conecta a internet** y no tiene servidor propio ni telemetría. Tus archivos no salen de tu PC.
- Solo guarda el tema elegido y un registro de errores en `%LOCALAPPDATA%\Conversor`.
- El instalador se conecta únicamente para descargar Python, las librerías (desde PyPI) y FFmpeg (con winget).

## Uso responsable

Convierte tus propios archivos o aquellos que tengas permiso para usar. Que un archivo esté publicado en internet no significa que sea libre de derechos.

## Licencia y créditos

- Código propio bajo licencia MIT: ver `LICENSE`.
- Componentes de terceros (PySide6, Python y FFmpeg) y sus licencias: ver `LICENCIAS.txt`.
- Proyecto independiente, sin relación con FFmpeg, Qt, NVIDIA ni Microsoft. Todas las marcas pertenecen a sus titulares.
- Desarrollado con IA por **@danigraphic**: [Instagram](https://www.instagram.com/danigraphic/) · [TikTok](https://www.tiktok.com/@danigraphic) · [YouTube](https://www.youtube.com/@danigraphic_yt) · [Facebook](https://www.facebook.com/danigraphic.es/)
