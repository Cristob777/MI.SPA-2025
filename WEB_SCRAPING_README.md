# Web Scraping - EpicBike.cl y BlueFishing.cl

Sistema de extracción de productos y categorías de las tiendas web epicbike.cl y bluefishing.cl.

## Características

- **Scraping robusto**: Usa Selenium para manejar JavaScript y contenido dinámico
- **Detección automática**: Identifica automáticamente categorías y productos
- **Paginación**: Maneja múltiples páginas de productos automáticamente
- **Información detallada**: Extrae nombre, precio, SKU, descripción, imágenes, etc.
- **Reintentos**: Sistema de reintentos automáticos para conexiones fallidas
- **Exportación**: Guarda resultados en JSON y opcionalmente en Supabase

## Instalación

### 1. Instalar Dependencias

```bash
# Instalar dependencias de Python
pip install -r requirements.txt

# Instalar Chrome/Chromium (si no está instalado)
# Ubuntu/Debian:
sudo apt-get update
sudo apt-get install -y chromium-browser chromium-chromedriver

# macOS:
brew install --cask google-chrome

# El driver de Chrome se descarga automáticamente vía webdriver-manager
```

### 2. Verificar Instalación

```bash
python -c "from selenium import webdriver; print('Selenium OK')"
python -c "from bs4 import BeautifulSoup; print('BeautifulSoup OK')"
```

## Uso

### Comando Básico

```bash
# Scrapear ambos sitios
python run_web_scraping.py

# Scrapear solo EpicBike
python run_web_scraping.py --sites epicbike

# Scrapear solo BlueFishing
python run_web_scraping.py --sites bluefishing
```

### Opciones Avanzadas

```bash
# Ejecutar sin modo headless (ver el navegador)
python run_web_scraping.py --no-headless

# Guardar en directorio personalizado
python run_web_scraping.py --output-dir ./mi_carpeta

# Guardar también en base de datos Supabase
python run_web_scraping.py --save-to-db

# Combinar opciones
python run_web_scraping.py --sites epicbike --no-headless --save-to-db
```

### Opciones Disponibles

| Opción | Descripción | Default |
|--------|-------------|---------|
| `--sites` | Sitios a scrapear: `epicbike`, `bluefishing`, `all` | `all` |
| `--headless` | Ejecutar navegador en modo headless | `True` |
| `--no-headless` | Mostrar navegador durante scraping | `False` |
| `--output-dir` | Directorio para archivos JSON | `data/scraped` |
| `--save-to-db` | Guardar en Supabase | `False` |

## Estructura de Datos

### Productos

Cada producto contiene:

```json
{
  "name": "Nombre del Producto",
  "url": "https://ejemplo.cl/producto/...",
  "price": 12990.0,
  "sku": "ABC123",
  "description": "Descripción del producto",
  "image_url": "https://ejemplo.cl/imagen.jpg",
  "category": "Categoría Principal",
  "categories": ["Cat1", "Cat2"],
  "brand": "Marca",
  "stock_status": "En stock",
  "tags": ["tag1", "tag2"],
  "batch_id": "uuid-del-batch",
  "extracted_at": "2025-12-13T10:00:00",
  "site": "epicbike"
}
```

### Categorías

Cada categoría contiene:

```json
{
  "name": "Nombre de Categoría",
  "url": "https://ejemplo.cl/categoria/...",
  "source": "menu",
  "extracted_at": "2025-12-13T10:00:00",
  "site": "epicbike"
}
```

## Archivos de Salida

Los resultados se guardan en 3 archivos por sitio:

```
data/scraped/
├── epicbike_products_20251213_100000.json
├── epicbike_categories_20251213_100000.json
├── epicbike_summary_20251213_100000.json
├── bluefishing_products_20251213_100000.json
├── bluefishing_categories_20251213_100000.json
└── bluefishing_summary_20251213_100000.json
```

### Formato de Summary

```json
{
  "batch_id": "uuid-del-batch",
  "extraction_timestamp": "2025-12-13T10:00:00",
  "success": true,
  "total_products": 150,
  "total_categories": 12,
  "duration_seconds": 245.6,
  "error_message": null
}
```

## Arquitectura

```
src/extractors/
├── base_scraper.py          # Clase base con funcionalidad común
├── epicbike_scraper.py      # Scraper específico para epicbike.cl
└── bluefishing_scraper.py   # Scraper específico para bluefishing.cl

run_web_scraping.py          # Script principal de ejecución
```

### Componentes

#### BaseScraper

Clase base que proporciona:
- Inicialización de Selenium WebDriver
- Gestión de sesiones HTTP
- Métodos de extracción de datos
- Manejo de errores y reintentos
- Limpieza de precios
- Context manager para cleanup automático

#### EpicBikeScraper

Scraper específico para epicbike.cl:
- Extracción de categorías desde navegación y sitemap
- Manejo de paginación de productos
- Extracción de datos detallados de productos
- Soporte para estructura WooCommerce

#### BlueFishingScraper

Scraper específico para bluefishing.cl:
- Extracción de categorías (Señuelos, Carretes, Cañas, etc.)
- Manejo de productos con brands (BADFISH, VARIVAS, etc.)
- Extracción de tags y metadata adicional
- Soporte para estructura WooCommerce

## Configuración de Supabase (Opcional)

Para guardar en Supabase, necesitas:

### 1. Configurar .env

```bash
SUPABASE_URL=https://tu-proyecto.supabase.co
SUPABASE_KEY=tu-api-key
```

### 2. Crear Tablas

```sql
-- Tabla de productos web
CREATE TABLE web_products (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    url TEXT UNIQUE NOT NULL,
    price NUMERIC,
    sku TEXT,
    description TEXT,
    image_url TEXT,
    category TEXT,
    categories TEXT[],
    brand TEXT,
    stock_status TEXT,
    tags TEXT[],
    site TEXT NOT NULL,
    batch_id UUID,
    extracted_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Tabla de categorías web
CREATE TABLE web_categories (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    url TEXT UNIQUE NOT NULL,
    source TEXT,
    site TEXT NOT NULL,
    extracted_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Índices
CREATE INDEX idx_web_products_site ON web_products(site);
CREATE INDEX idx_web_products_sku ON web_products(sku);
CREATE INDEX idx_web_products_batch ON web_products(batch_id);
CREATE INDEX idx_web_categories_site ON web_categories(site);
```

## Solución de Problemas

### Chrome/Chromium no encontrado

```bash
# Ubuntu/Debian
sudo apt-get install chromium-browser chromium-chromedriver

# macOS
brew install --cask google-chrome
```

### Error de permisos

```bash
chmod +x run_web_scraping.py
```

### Timeout o errores de conexión

- Verifica tu conexión a Internet
- Intenta sin modo headless: `--no-headless`
- Los scrapers tienen reintentos automáticos (3 intentos)

### Error 403 Forbidden

- Los sitios pueden tener protección anti-bot
- El scraper usa user-agents realistas y delays aleatorios
- Selenium ayuda a evitar detección

### Productos no se extraen

- Verifica que el sitio esté en línea
- Ejecuta sin headless para ver qué pasa
- Revisa los logs en consola

## Consideraciones Éticas y Legales

- ✅ Respeta robots.txt de los sitios
- ✅ Usa delays entre requests para no sobrecargar servidores
- ✅ No hagas scraping excesivo (1-2 veces al día máximo)
- ✅ Usa los datos solo para propósitos legítimos
- ⚠️ Verifica términos de servicio de cada sitio

## Frecuencia Recomendada

```bash
# Cron job para ejecutar diariamente a las 2 AM
0 2 * * * cd /ruta/al/proyecto && /usr/bin/python3 run_web_scraping.py --save-to-db >> /var/log/scraping.log 2>&1
```

## Performance

- **EpicBike**: ~3-5 minutos para ~150 productos
- **BlueFishing**: ~5-8 minutos para ~542 productos
- **Total**: ~8-13 minutos para ambos sitios

Factores que afectan el tiempo:
- Velocidad de Internet
- Cantidad de productos
- Modo headless vs visible
- Especificaciones del servidor

## Logs

Los logs se guardan automáticamente y se muestran en consola:

```
[INFO] Starting EpicBike.cl scraping
[INFO] Extracting categories from epicbike.cl
[INFO] Found 15 category links using selector: nav ul.menu li a
[INFO] Extracted 15 categories
[INFO] Extracting products from category: MTB
[INFO] Scraping page 1: https://epicbike.cl/categoria/mtb/
[INFO] Found 24 products using selector: ul.products li.product
...
```

## Próximas Mejoras

- [ ] API REST para consultar productos scrapeados
- [ ] Dashboard para visualizar productos
- [ ] Detección de cambios de precio
- [ ] Notificaciones de productos nuevos
- [ ] Reconciliación con SKUs de Bsale
- [ ] Scraping incremental (solo productos nuevos)
- [ ] Soporte para más sitios web

## Soporte

Para problemas o preguntas, revisa:
1. Este README
2. Logs en consola
3. Issues del proyecto
