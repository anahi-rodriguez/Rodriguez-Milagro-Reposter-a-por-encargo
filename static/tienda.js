const contenedor = document.querySelector("#productos");
const estado = document.querySelector("#estado-catalogo");
const busqueda = document.querySelector("#busqueda");
const dialogo = document.querySelector("#dialogo-producto");
const dialogoCarrito = document.querySelector("#dialogo-carrito");
const avisoCarrito = document.querySelector("#aviso-carrito");
const avisoTienda = document.querySelector("#aviso-tienda");
const lineasCarrito = document.querySelector("#lineas-carrito");
const carritoVacio = document.querySelector("#carrito-vacio");
const MAX_CANTIDAD = 99;
const CLAVE_CARRITO = "dulceEncargoCarritoV1";
const PREFIJO_CARRITO_USUARIO = "dulceEncargoCarritoUsuario_";
const numeroHNL = new Intl.NumberFormat("es-HN", {
  style: "currency",
  currency: "HNL",
  maximumFractionDigits: 2,
});
let productos = [];
let catalogoPorId = new Map();
let carrito = new Map();
let idUsuarioCarrito = null;
let catalogoValido = false;
let avisoTimeout;

function texto(tag, clase, contenido) {
  const elemento = document.createElement(tag);
  if (clase) elemento.className = clase;
  elemento.textContent = contenido;
  return elemento;
}

function mostrarAvisoCarrito(mensaje, tipo) {
  avisoCarrito.textContent = mensaje;
  avisoTienda.textContent = mensaje;
  avisoCarrito.classList.toggle("error", tipo === "error");
  avisoCarrito.classList.toggle("exito", tipo === "exito");
  avisoCarrito.classList.toggle("info", tipo === "info");
  avisoTienda.classList.toggle("error", tipo === "error");
  avisoTienda.classList.toggle("exito", tipo === "exito");
  avisoTienda.classList.toggle("info", tipo === "info");
  window.clearTimeout(avisoTimeout);
  if (mensaje) {
    avisoTimeout = window.setTimeout(() => {
      avisoCarrito.textContent = "";
      avisoTienda.textContent = "";
      avisoCarrito.classList.remove("error", "exito", "info");
      avisoTienda.classList.remove("error", "exito", "info");
    }, 6000);
  }
}

function actualizarContadorCarrito() {
  const cantidad = Array.from(carrito.values()).reduce((total, valor) => total + valor, 0);
  const contador = document.querySelector("#contador-carrito");
  contador.textContent = String(cantidad);
  document.querySelector("#abrir-carrito").setAttribute(
    "aria-label",
    "Abrir carrito, " + cantidad + (cantidad === 1 ? " artículo" : " artículos")
  );
}

function claveCarritoActual() {
  return idUsuarioCarrito === null
    ? CLAVE_CARRITO
    : PREFIJO_CARRITO_USUARIO + String(idUsuarioCarrito);
}

function persistirCarrito(clave = claveCarritoActual()) {
  try {
    const items = [];
    for (const [product_id, quantity] of carrito) {
      items.push({ product_id, quantity });
    }
    localStorage.setItem(clave, JSON.stringify({ version: 1, items }));
    return true;
  } catch {
    mostrarAvisoCarrito(
      "No se pudo guardar el carrito en este navegador. La selección seguirá disponible mientras esta página permanezca abierta.",
      "error"
    );
    return false;
  }
}

function eliminarDatosGuardados(clave = claveCarritoActual()) {
  try {
    localStorage.removeItem(clave);
    return true;
  } catch {
    // La tienda sigue funcionando con el carrito temporal en memoria.
    return false;
  }
}

function cargarCarritoGuardado(clave = claveCarritoActual()) {
  carrito = new Map();
  let guardado;
  try {
    guardado = localStorage.getItem(clave);
  } catch {
    mostrarAvisoCarrito(
      "Este navegador no permite leer el carrito guardado. Puedes continuar con una selección temporal.",
      "error"
    );
    return;
  }
  if (guardado === null) return;

  try {
    const datos = JSON.parse(guardado);
    if (!datos || datos.version !== 1 || !Array.isArray(datos.items)) {
      throw new Error("Formato de carrito inválido");
    }
    const recuperado = new Map();
    for (const item of datos.items) {
      if (!item || typeof item !== "object") throw new Error("Artículo inválido");
      const propiedades = Object.keys(item);
      if (
        propiedades.length !== 2 ||
        !propiedades.includes("product_id") ||
        !propiedades.includes("quantity")
      ) {
        throw new Error("El carrito contiene campos inesperados");
      }
      const id = item.product_id;
      const cantidad = item.quantity;
      if (!Number.isSafeInteger(id) || id < 1) throw new Error("Identificador inválido");
      if (!Number.isSafeInteger(cantidad) || cantidad < 1 || cantidad > MAX_CANTIDAD) {
        throw new Error("Cantidad inválida");
      }
      const nuevaCantidad = (recuperado.get(id) || 0) + cantidad;
      if (nuevaCantidad > MAX_CANTIDAD) throw new Error("Cantidad repetida inválida");
      recuperado.set(id, nuevaCantidad);
    }
    carrito = recuperado;
  } catch {
    carrito.clear();
    eliminarDatosGuardados(clave);
    mostrarAvisoCarrito(
      "El carrito guardado estaba dañado o tenía datos inválidos. Se vació para que puedas empezar de nuevo.",
      "error"
    );
  }
}

function cargarCarritoInvitado() {
  idUsuarioCarrito = null;
  if (!catalogoValido) return false;
  cargarCarritoGuardado(CLAVE_CARRITO);
  conciliarCarritoConCatalogo();
  renderizarCarrito();
  return true;
}

function cargarCarritoDeUsuario(id) {
  if (!Number.isSafeInteger(id) || id < 1) return false;
  idUsuarioCarrito = id;
  if (!catalogoValido) return false;
  cargarCarritoGuardado(claveCarritoActual());
  conciliarCarritoConCatalogo();
  renderizarCarrito();
  return true;
}

function transferirCarritoInvitadoAUsuario(id) {
  if (!Number.isSafeInteger(id) || id < 1 || !catalogoValido) return false;
  const invitado = new Map(carrito);
  idUsuarioCarrito = id;
  cargarCarritoGuardado(claveCarritoActual());
  let recortado = false;
  for (const [productoId, cantidad] of invitado) {
    if (!catalogoPorId.has(productoId)) continue;
    const combinado = (carrito.get(productoId) || 0) + cantidad;
    if (combinado > MAX_CANTIDAD) recortado = true;
    carrito.set(productoId, Math.min(combinado, MAX_CANTIDAD));
  }
  const guardado = persistirCarrito();
  if (guardado) eliminarDatosGuardados(CLAVE_CARRITO);
  conciliarCarritoConCatalogo();
  renderizarCarrito();
  if (!guardado) return false;
  if (recortado) {
    mostrarAvisoCarrito("Se combinaron los carritos y se limito una cantidad al maximo permitido.", "info");
  }
  return true;
}
function conciliarCarritoConCatalogo() {
  const retirados = [];
  for (const id of carrito.keys()) {
    if (!catalogoPorId.has(id)) {
      carrito.delete(id);
      retirados.push(id);
    }
  }
  if (retirados.length) {
    const guardado = persistirCarrito();
    if (guardado) {
      mostrarAvisoCarrito(
        "Quitamos del carrito un producto que ya no está disponible en el catálogo.",
        "error"
      );
    }
  }
  renderizarCarrito();
}

function agregarAlCarrito(id) {
  const producto = catalogoPorId.get(id);
  if (!producto) {
    mostrarAvisoCarrito("Este producto ya no está disponible en el catálogo.", "error");
    return;
  }
  const actual = carrito.get(id) || 0;
  if (actual >= MAX_CANTIDAD) {
    mostrarAvisoCarrito("Alcanzaste el máximo de " + MAX_CANTIDAD + " unidades por producto.", "error");
    return;
  }
  carrito.set(id, actual + 1);
  const guardado = persistirCarrito();
  renderizarCarrito();
  if (guardado) mostrarAvisoCarrito(producto.nombre + " se agregó al carrito.", "exito");
}

function incrementarCantidad(id) {
  const actual = carrito.get(id);
  if (!catalogoPorId.has(id)) {
    carrito.delete(id);
    persistirCarrito();
    renderizarCarrito();
    mostrarAvisoCarrito("Quitamos un producto que ya no está disponible.", "error");
    return;
  }
  if (!Number.isSafeInteger(actual) || actual < 1 || actual >= MAX_CANTIDAD) return;
  carrito.set(id, actual + 1);
  persistirCarrito();
  renderizarCarrito();
}

function disminuirCantidad(id) {
  const actual = carrito.get(id);
  if (!Number.isSafeInteger(actual) || actual <= 1) return;
  carrito.set(id, actual - 1);
  persistirCarrito();
  renderizarCarrito();
}

function eliminarProductoCarrito(id) {
  carrito.delete(id);
  persistirCarrito();
  renderizarCarrito();
}

function vaciarCarrito() {
  carrito.clear();
  const guardado = persistirCarrito();
  renderizarCarrito();
  if (guardado) mostrarAvisoCarrito("El carrito quedó vacío.", "exito");
}

function obtenerResumenCarrito() {
  if (!catalogoValido) return null;
  const items = [];
  let total = 0;
  let diasPreparacion = 0;
  for (const [productoId, cantidad] of carrito) {
    const producto = catalogoPorId.get(productoId);
    const precio = Number(producto && producto.precio_base);
    if (!producto || !Number.isSafeInteger(cantidad) || cantidad < 1 ||
        !Number.isFinite(precio) || precio <= 0) return null;
    total += precio * cantidad;
    diasPreparacion = Math.max(diasPreparacion, Number(producto.dias_preparacion) || 0);
    items.push({ product_id: productoId, quantity: cantidad, nombre: producto.nombre, precio });
  }
  if (!items.length) return null;
  return { items, total: Math.round((total + Number.EPSILON) * 100) / 100, diasPreparacion };
}

function vaciarCarritoTrasPedidoCreado() {
  carrito.clear();
  const almacenamientoLimpiado = eliminarDatosGuardados();
  renderizarCarrito();
  return almacenamientoLimpiado;
}

function renderizarCarrito() {
  lineasCarrito.replaceChildren();
  let subtotal = 0;
  for (const [id, cantidad] of carrito) {
    const producto = catalogoPorId.get(id);
    if (!producto) continue;
    const precio = Number(producto.precio_base);
    if (!Number.isFinite(precio) || precio <= 0) continue;
    const importe = precio * cantidad;
    subtotal += importe;

    const linea = document.createElement("article");
    linea.className = "linea-carrito";
    const datos = document.createElement("div");
    datos.className = "datos-linea";
    datos.append(texto("h3", "", producto.nombre));
    datos.append(texto("p", "precio-unitario", numeroHNL.format(precio) + " por unidad"));
    datos.append(texto("p", "subtotal-linea", "Subtotal: " + numeroHNL.format(importe)));

    const controles = document.createElement("div");
    controles.className = "controles-cantidad";
    const menos = texto("button", "control-cantidad", "−");
    menos.type = "button";
    menos.setAttribute("aria-label", "Disminuir cantidad de " + producto.nombre);
    menos.disabled = cantidad <= 1;
    menos.addEventListener("click", () => disminuirCantidad(id));
    const numero = texto("span", "cantidad-linea", String(cantidad));
    const mas = texto("button", "control-cantidad", "+");
    mas.type = "button";
    mas.setAttribute("aria-label", "Aumentar cantidad de " + producto.nombre);
    mas.disabled = cantidad >= MAX_CANTIDAD;
    mas.addEventListener("click", () => incrementarCantidad(id));
    const quitar = texto("button", "quitar-linea", "Eliminar");
    quitar.type = "button";
    quitar.addEventListener("click", () => eliminarProductoCarrito(id));
    controles.append(menos, numero, mas, quitar);
    linea.append(datos, controles);
    lineasCarrito.append(linea);
  }

  const vacio = carrito.size === 0;
  carritoVacio.hidden = !vacio;
  lineasCarrito.hidden = vacio;
  document.querySelector("#vaciar-carrito").disabled = vacio;
  document.querySelector("#subtotal-carrito").textContent = numeroHNL.format(subtotal);
  document.querySelector("#total-carrito").textContent = numeroHNL.format(subtotal);
  actualizarContadorCarrito();
}

function filtrarProductos() {
  const consulta = busqueda.value.trim().toLocaleLowerCase("es");
  const encontrados = productos.filter((producto) =>
    (producto.nombre + " " + producto.tipo).toLocaleLowerCase("es").includes(consulta)
  );
  contenedor.replaceChildren();
  if (encontrados.length === 0) {
    contenedor.append(texto("p", "vacio", productos.length
      ? "No encontramos productos con esa búsqueda."
      : "El catálogo no tiene productos disponibles por el momento."));
    return;
  }

  for (const producto of encontrados) {
    const tarjeta = document.createElement("article");
    tarjeta.className = "tarjeta";
    const ilustracion = texto("div", "ilustracion", "🍰");
    ilustracion.setAttribute("aria-hidden", "true");
    const contenido = document.createElement("div");
    contenido.className = "tarjeta-contenido";
    contenido.append(texto("p", "etiqueta", producto.tipo));
    contenido.append(texto("h3", "", producto.nombre));

    const acciones = document.createElement("div");
    acciones.className = "acciones-producto";
    const ver = texto("button", "boton-secundario", "Ver detalle");
    ver.type = "button";
    ver.addEventListener("click", () => mostrarDetalle(producto.id));
    const agregar = texto("button", "boton-detalle", "Agregar");
    agregar.type = "button";
    agregar.addEventListener("click", () => agregarAlCarrito(producto.id));
    acciones.append(ver, agregar);

    const fila = document.createElement("div");
    fila.className = "fila-tarjeta";
    fila.append(texto("p", "precio", numeroHNL.format(producto.precio_base)));
    contenido.append(fila, acciones);
    tarjeta.append(ilustracion, contenido);
    contenedor.append(tarjeta);
  }
}

async function mostrarDetalle(id) {
  const nombre = document.querySelector("#detalle-nombre");
  const tipo = document.querySelector("#detalle-tipo");
  const precio = document.querySelector("#detalle-precio");
  const preparacion = document.querySelector("#detalle-preparacion");
  const agregar = document.querySelector("#detalle-agregar");
  nombre.textContent = "Cargando…";
  tipo.textContent = "";
  precio.textContent = "";
  preparacion.textContent = "";
  agregar.disabled = true;
  dialogo.showModal();

  try {
    const respuesta = await fetch("/catalogo/productos/" + encodeURIComponent(id));
    if (!respuesta.ok) throw new Error("No se pudo cargar el detalle.");
    const producto = await respuesta.json();
    const productoActual = catalogoPorId.get(producto.id);
    if (!productoActual) throw new Error("El producto ya no está en el catálogo.");
    nombre.textContent = producto.nombre;
    tipo.textContent = producto.tipo;
    precio.textContent = numeroHNL.format(producto.precio_base);
    preparacion.textContent = "Tiempo de preparación: " + producto.dias_preparacion + " " +
      (producto.dias_preparacion === 1 ? "día" : "días") + ".";
    agregar.disabled = false;
    agregar.onclick = () => agregarAlCarrito(producto.id);
  } catch {
    nombre.textContent = "Detalle no disponible";
    preparacion.textContent = "El producto ya no está disponible. Actualiza el catálogo e intenta de nuevo.";
  }
}

async function cargarCatalogo() {
  try {
    const respuesta = await fetch("/catalogo/productos");
    if (!respuesta.ok) throw new Error("No se pudo cargar el catalogo.");
    productos = await respuesta.json();
    catalogoPorId = new Map(
      productos
        .filter((producto) => Number.isSafeInteger(producto.id) && producto.id > 0)
        .map((producto) => [producto.id, producto])
    );
    estado.textContent = productos.length
  ? "Pequeños antojos, grandes momentos"
  : "El catalogo esta vacio por el momento.";
    estado.classList.remove("error");
    catalogoValido = true;
    filtrarProductos();
    return true;
  } catch {
    catalogoValido = false;
    productos = [];
    catalogoPorId.clear();
    estado.textContent = "No pudimos cargar el catalogo. Intenta nuevamente mas tarde.";
    estado.classList.add("error");
    contenedor.replaceChildren();
    mostrarAvisoCarrito(
      "No se pudo validar el catalogo; el carrito quedara temporalmente sin cargar. Intenta recargar.",
      "error"
    );
    return false;
  } finally {
    contenedor.setAttribute("aria-busy", "false");
  }
}
busqueda.addEventListener("input", filtrarProductos);
document.querySelector("#cerrar-detalle").addEventListener("click", () => dialogo.close());
dialogo.addEventListener("click", (evento) => {
  if (evento.target === dialogo) dialogo.close();
});
document.querySelector("#abrir-carrito").addEventListener("click", () => dialogoCarrito.showModal());
document.querySelector("#cerrar-carrito").addEventListener("click", () => dialogoCarrito.close());
document.querySelector("#vaciar-carrito").addEventListener("click", vaciarCarrito);
document.querySelector("#continuar-compra").addEventListener("click", () => {
  if (window.DulceEncargoCuenta) {
    window.DulceEncargoCuenta.iniciarCompra();
    return;
  }
  mostrarAvisoCarrito(
    "La confirmación y creación de pedidos se habilitará en una etapa posterior. No se creó ningún pedido.",
    "info"
  );
});
dialogoCarrito.addEventListener("click", (evento) => {
  if (evento.target === dialogoCarrito) dialogoCarrito.close();
});
const cargaCatalogo = cargarCatalogo();
window.DulceEncargoTienda = {
  catalogoListo: cargaCatalogo,
  cargarCarritoInvitado,
  cargarCarritoDeUsuario,
  transferirCarritoInvitadoAUsuario,
  obtenerResumenCarrito,
  vaciarCarritoTrasPedidoCreado,
  mostrarAviso: mostrarAvisoCarrito,
};
