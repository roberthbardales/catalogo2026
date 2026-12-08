# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

`README.md` puede estar desactualizado; ante conflicto manda el código.

## Proyecto

Catálogo y cotizador en línea para Solutions Mech Perú. Django 3.2 (Python 3.10), PostgreSQL, templates de Django con Bootstrap 5 y JavaScript vanilla por CDN. No hay build de frontend. Textos de la interfaz, mensajes y commits en español.

## Comandos

```powershell
venv\Scripts\activate
pip install -r requirements.txt
python manage.py runserver
python manage.py check
python manage.py makemigrations
python manage.py migrate

python manage.py test applications
python manage.py test applications.inventory.tests.NombreTestCase.test_metodo

# Datos de prueba, en este orden
python fixtures/seed_data.py            # categorías, marcas, 100 productos, usuarios admin/ventas/cliente
python fixtures/assign_images.py        # reparte media/products/ entre productos sin imagen
python fixtures/deactivate_no_image.py  # desactiva los que sigan sin imagen
```

- No hay linter ni formateador configurado.
- Aún no hay tests escritos (los `tests.py` están vacíos). `manage.py test` necesita que el usuario de PostgreSQL tenga permiso `CREATEDB`.
- `.env` en la raíz es obligatorio: `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DB_*`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`.
- El backend de correo es SMTP real también en desarrollo: enviar una cotización manda un email de verdad.

## Arquitectura

Las apps viven en `applications/` y se importan como `applications.<app>`. Cada `urls.py` declara `app_name = 'app_<app>'`, así que los nombres se invierten como `app_home:products`, `app_users:perfil`, etc.

| App | Prefijo | Responsabilidad |
|---|---|---|
| `home` | `/` | Portal público y APIs JSON (`/api/productos/` para el buscador del header, `/api/productos/filtrar/` para el sidebar). Sin modelos. |
| `products` | `/products/` | Modelos del catálogo y CRUD del panel. Ojo: `/productos/` (público) es de `home`. |
| `quotations` | `/` | Carrito en sesión, detalle público de producto (`/cotizacion/<slug>/`), envío por email y listado en el panel (`/cotizaciones/`). |
| `inventory` | `/inventory/` | Movimientos de stock. |
| `users` | `/users/` | `User` propio (login por email), panel, dashboard y permisos. |

### Permisos

El rol está en `User.occupation` (`'0'` Administrador, `'1'` Ventas, `'2'` Cliente); no se usan grupos ni permisos de Django. Las vistas del panel heredan de `AdministradorPermisoMixin` o `VentasPermisoMixin` (`applications/users/mixins.py`); `is_superuser` pasa ambos. La visibilidad de ítems en `templates/include/panel_sidebar.html` se controla aparte y debe mantenerse en línea con el mixin de la vista.

`UserListView` es particular: un superuser ve solo administradores; un administrador no superuser ve al resto y es el único que ve el botón de crear usuario.

### Flujos que cruzan varios archivos

- **Carrito**: `request.session['quotation_cart']` es `{str(product_id): cantidad}`. Lo modifica `QuotationCartToggleView` (acciones `add`, `decrement`, `remove`, `set`), llamado con `fetch` desde `home/index.html`, `home/products.html` y `quotation_build.html`. El badge del header sale de `cart_count_processor`.
- **Cotizaciones**: hay dos caminos de creación, `QuotationCreateFromCartView` (carrito) y `CreateQuotationView` (un solo producto). Cada uno arma su propio HTML de email dentro de `quotations/views.py`, con el destinatario interno escrito en el código; un cambio al correo se hace en ambos. Ese HTML es un f-string: todo dato de texto que se inserte va con `escape()`. `QuotationItem` guarda copia de nombre, SKU y precio. La confirmación se señala distinto en cada camino: query string (`?sent=1&email=`) en el carrito, sesión (`quotation_sent`) en el detalle.
- **Precios**: usar `Product.effective_price` (respeta `sale_price`), no `price`. Las respuestas JSON de `home/views.py` se serializan a mano, así que un campo nuevo no aparece solo. Se muestran sin decimales y con coma de miles: filtro `miles` (`{% load price_tags %}`) en templates, `Math.round(...).toLocaleString('en-US')` en JS y `:,.0f` en los correos.
- **Filtros públicos**: `/productos/` usa `?categories=1,2&brands=3&q=`; el listado del panel usa `?category=&brand=` en singular. `ProductsView` y `ProductFilterAPIView` repiten la misma lógica de filtrado y deben cambiar juntas.
- **Stock**: `inventory/signals.py` ajusta `Product.stock` solo al **crear** un `StockMovement`; editarlo o borrarlo no revierte nada. La validación de stock insuficiente está en `StockMovementForm`, no en el modelo.
- **Context processors**: `applications/procesors.py` (así escrito) inyecta `whatsapp_number`, `nav_categories` y `header_cart_count` en todos los templates; se registran en `catalogo2026/settings.py`.

### Templates

Todos están en `templates/` (raíz), no dentro de las apps. `base.html` define bloques vacíos y cada área tiene su base: `home/base_home.html`, `products/base_products.html`, `users/base_users.html` y `users/base_panel.html` (sidebar + bloque `panel_content`).

`static/css/theme.css`, cargado en `base.html`, define la paleta (`--web-*`) y sobrescribe las variables de Bootstrap: usar esas variables, no colores sueltos.

`static/css/product-card.css` contiene también los estilos del footer: un template público nuevo debe cargarlo en `{% block extra_css %}` o el footer sale sin estilo.

## Estado conocido

`CategoriesView`, `BrandsView` y `WarrantyView` apuntan a `home/categories.html`, `home/brands.html` y `home/warranty.html`, que fueron eliminados (commit `5b10f67`): `/categorias/`, `/marcas/` y `/garantia/` fallan con `TemplateDoesNotExist`. `ContactView` renderiza `home/about.html`.
