// ---------- Sección de Pedidos ----------
const ESTADOS = ["pendiente", "confirmado", "en_preparacion", "entregado", "cancelado"];
const NOMBRES_ESTADO = {
  pendiente: "Pendiente",
  confirmado: "Confirmado",
  en_preparacion: "En preparación",
  entregado: "Entregado",
  cancelado: "Cancelado",
};
let nombresClientes = {};
let listaClientes = [];
let catalogoProductos = [];

// Crea un elemento con texto (textContent evita que se ejecute código escrito por un usuario)
function el(etiqueta, texto = "", clase = "") {
  const nodo = document.createElement(etiqueta);
  if (texto !== "") nodo.textContent = texto;
  if (clase) nodo.className = clase;
  return nodo;
}

function dinero(valor) {
  return "L " + Number(valor).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function fechaLegible(texto) {
  const [anio, mes, dia] = String(texto).slice(0, 10).split("-").map(Number);
  const meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  return dia + " " + meses[mes - 1] + " " + anio;
}

function fechaEnDias(dias) {
  const f = new Date();
  f.setDate(f.getDate() + dias);
  return f.getFullYear() + "-" + String(f.getMonth() + 1).padStart(2, "0") + "-" + String(f.getDate()).padStart(2, "0");
}

function etiquetaEstado(estado) {
  return el("span", NOMBRES_ESTADO[estado] || estado, "estado " + estado);
}

// Un cuadrito "título + valor" para el detalle
function dato(titulo, valor, clase = "") {
  const caja = el("div", "", "dato " + clase);
  caja.appendChild(el("span", titulo));
  caja.appendChild(el("strong", valor));
  return caja;
}

// Celda con un círculo de color con la inicial del cliente + su nombre
function celdaCliente(nombre) {
  const celda = el("td");
  const contenedor = el("div", "", "cliente");
  contenedor.appendChild(el("span", nombre.charAt(0).toUpperCase(), "avatar c" + (nombre.length % 5)));
  contenedor.appendChild(el("span", nombre));
  celda.appendChild(contenedor);
  return celda;
}

// ---------- Menú desplegable de acciones (⋯) ----------
let menuAbierto = null;
let botonDelMenu = null;

function esAdmin() {
  return document.body.dataset.rol === "admin";
}

function cerrarMenuAcciones() {
  if (menuAbierto) menuAbierto.remove();
  menuAbierto = null;
  botonDelMenu = null;
}

function abrirMenuAcciones(boton, opciones) {
  const eraElMismo = botonDelMenu === boton;
  cerrarMenuAcciones();
  if (eraElMismo) return; // un segundo clic cierra el menú

  const menu = el("div", "", "menu-acciones");
  for (const opcion of opciones) {
    const item = el("button", opcion.texto, "item-menu " + (opcion.clase || ""));
    item.addEventListener("click", () => {
      cerrarMenuAcciones();
      opcion.accion();
    });
    menu.appendChild(item);
  }
  document.body.appendChild(menu);

  // Se coloca justo debajo del botón (position: fixed, así la tabla no lo recorta)
  const caja = boton.getBoundingClientRect();
  const alto = menu.offsetHeight;
  const arriba = caja.bottom + 4 + alto > window.innerHeight ? caja.top - alto - 4 : caja.bottom + 4;
  menu.style.top = arriba + "px";
  menu.style.left = Math.max(8, caja.right - menu.offsetWidth) + "px";
  menuAbierto = menu;
  botonDelMenu = boton;
}

document.addEventListener("click", (evento) => {
  if (!evento.target.closest(".menu-acciones") && !evento.target.closest(".btn-mas")) cerrarMenuAcciones();
});
window.addEventListener("scroll", cerrarMenuAcciones, true);

// ---------- Listado ----------
async function cargarPedidos() {
  try {
    const estado = $("filtro-estado").value;
    const [pedidos, clientes] = await Promise.all([
      llamarApi(estado ? "/pedidos/?estado=" + estado : "/pedidos/"),
      llamarApi("/clientes/"),
    ]);
    nombresClientes = {};
    for (const c of clientes) nombresClientes[c.id] = c.nombre;
    dibujarPedidos(pedidos);
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function dibujarPedidos(pedidos) {
  const cuerpo = $("filas-pedidos");
  cuerpo.innerHTML = "";

  const vigentes = pedidos.filter((p) => p.estado !== "cancelado");
  const suma = vigentes.reduce((acum, p) => acum + p.total, 0);
  $("resumen-lista").textContent = pedidos.length + " pedido(s) · Ventas (sin cancelados): " + dinero(suma);

  if (pedidos.length === 0) {
    const fila = el("tr");
    const celda = el("td", "No hay pedidos", "vacio");
    celda.colSpan = 9;
    fila.appendChild(celda);
    cuerpo.appendChild(fila);
    return;
  }

  for (const p of pedidos) {
    const fila = el("tr");
    fila.appendChild(el("td", "#" + p.id));
    fila.appendChild(celdaCliente(nombresClientes[p.cliente_id] || "Cliente " + p.cliente_id));
    fila.appendChild(el("td", fechaLegible(p.fecha_entrega)));
    fila.appendChild(el("td", fechaLegible(p.fecha_inicio_preparacion), "fecha-preparacion"));
    fila.appendChild(el("td", dinero(p.total), "dinero num"));
    fila.appendChild(el("td", dinero(p.anticipo), "dinero num"));
    fila.appendChild(el("td", dinero(p.total - p.anticipo), "dinero num"));

    const celdaEstado = el("td");
    celdaEstado.appendChild(etiquetaEstado(p.estado));
    fila.appendChild(celdaEstado);

    const acciones = el("td");
    acciones.appendChild(crearBoton("Ver", "secundario", () => verPedido(p.id)));

    // Lo demás va en un menú desplegable, así todas las filas se ven iguales
    const opciones = [];
    if (p.estado === "pendiente") {
      opciones.push({ texto: "Confirmar pedido", clase: "exito", accion: () => confirmarPedido(p.id) });
    }
    if (p.estado === "confirmado") {
      opciones.push({ texto: "Pasar a en preparación", accion: () => cambiarEstadoPedido(p.id, "en_preparacion") });
    }
    if (p.estado === "confirmado" || p.estado === "en_preparacion") {
      opciones.push({ texto: "Marcar como entregado", clase: "exito", accion: () => cambiarEstadoPedido(p.id, "entregado") });
    }
    if (p.estado !== "entregado" && p.estado !== "cancelado") {
      opciones.push({ texto: "Editar pedido", accion: () => abrirEditarPedido(p.id) });
      opciones.push({ texto: "Cancelar pedido", clase: "peligro", accion: () => cambiarEstadoPedido(p.id, "cancelado") });
    }
    if (esAdmin()) {
      opciones.push({ texto: "Eliminar pedido", clase: "peligro", accion: () => eliminarPedido(p.id) });
    }
    if (opciones.length > 0) {
      const mas = crearBoton("⋯", "secundario btn-mas", () => abrirMenuAcciones(mas, opciones));
      mas.title = "Más acciones";
      acciones.appendChild(mas);
    }
    fila.appendChild(acciones);

    cuerpo.appendChild(fila);
  }
}

// ---------- Detalle de un pedido ----------
async function verPedido(id) {
  try {
    const [pedido, ingredientes] = await Promise.all([
      llamarApi("/pedidos/" + id),
      llamarApi("/pedidos/" + id + "/ingredientes"),
    ]);
    const pendiente = pedido.estado === "pendiente";
    const cont = $("contenido-detalle");
    cont.innerHTML = "";

    // Encabezado
    const cabecera = el("div", "", "det-cabecera");
    cabecera.appendChild(el("h3", "Pedido #" + pedido.id));
    cabecera.appendChild(etiquetaEstado(pedido.estado));
    cont.appendChild(cabecera);

    // Datos generales
    const info = el("div", "", "det-info");
    info.appendChild(dato("Cliente", nombresClientes[pedido.cliente_id] || "Cliente " + pedido.cliente_id));
    info.appendChild(dato("Fecha del pedido", fechaLegible(pedido.fecha_pedido)));
    info.appendChild(dato("Fecha de entrega", fechaLegible(pedido.fecha_entrega)));
    info.appendChild(dato("Inicio recomendado", fechaLegible(pedido.fecha_inicio_preparacion)));
    info.appendChild(dato("Dirección", pedido.direccion));
    cont.appendChild(info);

    // Dinero
    const plata = el("div", "", "det-dinero");
    plata.appendChild(dato("Total", dinero(pedido.total)));
    plata.appendChild(dato("Anticipo", dinero(pedido.anticipo)));
    plata.appendChild(dato("Saldo pendiente", dinero(pedido.total - pedido.anticipo), "saldo"));
    cont.appendChild(plata);

    // Productos
    cont.appendChild(el("h4", "Productos del pedido"));
    cont.appendChild(armarTabla(
      ["Cant.", "Producto", "Precio", "Subtotal"],
      pedido.detalles.map((d) => {
        const producto = el("td", d.producto);
        if (d.personalizacion) producto.appendChild(el("small", "Personalización: " + d.personalizacion));
        return [
          el("td", d.cantidad),
          producto,
          el("td", dinero(d.precio_unitario), "dinero num"),
          el("td", dinero(d.precio_unitario * d.cantidad), "dinero num"),
        ];
      }),
    ));

    // Ingredientes
    cont.appendChild(el("h4", "Ingredientes necesarios"));
    const titulos = pendiente ? ["Ingrediente", "Necesario", "En inventario", "Estado"] : ["Ingrediente", "Necesario"];
    cont.appendChild(armarTabla(
      titulos,
      ingredientes.map((i) => {
        const celdas = [el("td", i.ingrediente), el("td", i.necesario + " " + i.unidad)];
        if (pendiente) {
          celdas.push(el("td", i.existencia + " " + i.unidad));
          celdas.push(el("td", i.alcanza ? "Alcanza" : "Falta", i.alcanza ? "ok" : "falta"));
        }
        return celdas;
      }),
    ));

    if (pendiente) {
      const faltan = ingredientes.some((i) => !i.alcanza);
      cont.appendChild(el("p", faltan
        ? "No se puede confirmar todavía: faltan ingredientes en el inventario."
        : "Hay ingredientes suficientes para confirmar este pedido.", faltan ? "nota alerta" : "nota"));
    } else if (["confirmado", "en_preparacion", "entregado"].includes(pedido.estado)) {
      cont.appendChild(el("p", "Estos ingredientes ya se descontaron del inventario al confirmar el pedido.", "nota"));
    }
    $("dialogo-detalle").showModal();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

// Arma una tabla pequeña: encabezados (texto) y filas (listas de <td>)
function armarTabla(titulos, filas) {
  const envoltura = el("div", "", "tabla-mini");
  const tabla = el("table");
  const cabecera = el("tr");
  for (const t of titulos) cabecera.appendChild(el("th", t));
  const thead = el("thead");
  thead.appendChild(cabecera);
  tabla.appendChild(thead);
  const tbody = el("tbody");
  for (const celdas of filas) {
    const fila = el("tr");
    for (const c of celdas) fila.appendChild(c);
    tbody.appendChild(fila);
  }
  tabla.appendChild(tbody);
  envoltura.appendChild(tabla);
  return envoltura;
}

$("btn-cerrar-detalle").addEventListener("click", () => $("dialogo-detalle").close());

// ---------- Confirmar y eliminar (con ventana propia) ----------
async function confirmarPedido(id) {
  const seguro = await confirmar({
    titulo: "¿Confirmar el pedido #" + id + "?",
    mensaje: "Se descontarán del inventario los ingredientes que necesita este pedido.",
    textoSi: "Sí, confirmar",
    icono: "confirmar",
  });
  if (!seguro) return;
  try {
    await llamarApi("/pedidos/" + id + "/confirmar", { method: "PUT" });
    mostrarMensaje("Pedido confirmado e inventario actualizado");
    cargarPedidos();
  } catch (error) {
    mostrarMensaje(error.message, "error"); // aquí aparece qué ingredientes faltan
  }
}

async function eliminarPedido(id) {
  const seguro = await confirmar({
    titulo: "¿Eliminar el pedido #" + id + "?",
    mensaje: "Se borrará el pedido con todo su detalle. Esta acción no se puede deshacer.",
    textoSi: "Sí, eliminar",
    peligro: true,
    icono: "eliminar",
  });
  if (!seguro) return;
  try {
    const respuesta = await llamarApi("/pedidos/" + id, { method: "DELETE" });
    mostrarMensaje(respuesta.mensaje);
    cargarPedidos();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

// ---------- Nuevo pedido ----------
function actualizarResumen() {
  let total = 0;
  for (const linea of $("lineas-productos").children) {
    const idProducto = Number(linea.querySelector("select").value);
    const producto = catalogoProductos.find((p) => p.id === idProducto);
    const cantidad = Number(linea.querySelector("input[name=cantidad]").value) || 0;
    if (producto) total += producto.precio_base * cantidad;
  }
  $("resumen-pedido").textContent =
    "Total estimado: " + dinero(total) + "   ·   Anticipo mínimo (50 %): " + dinero(total / 2);
}

function agregarLinea() {
  const linea = el("div", "", "linea-producto");

  const selector = el("select");
  for (const p of catalogoProductos) {
    const opcion = el("option", p.nombre + " (" + dinero(p.precio_base) + ")");
    opcion.value = p.id;
    selector.appendChild(opcion);
  }

  const cantidad = el("input");
  cantidad.type = "number";
  cantidad.name = "cantidad";
  cantidad.min = "1";
  cantidad.value = "1";

  const extra = el("input");
  extra.type = "text";
  extra.name = "personalizacion";
  extra.placeholder = "Personalización (opcional)";

  const quitar = crearBoton("✕", "peligro", () => {
    linea.remove();
    actualizarResumen();
  });
  quitar.type = "button";

  selector.addEventListener("change", actualizarResumen);
  cantidad.addEventListener("input", actualizarResumen);

  linea.append(selector, cantidad, extra, quitar);
  $("lineas-productos").appendChild(linea);
  actualizarResumen();
}

async function abrirNuevoPedido() {
  try {
    [listaClientes, catalogoProductos] = await Promise.all([
      llamarApi("/clientes/"),
      llamarApi("/productos/"),
    ]);
    const selectorCliente = $("pedido-cliente");
    selectorCliente.innerHTML = "";
    for (const c of listaClientes) {
      const opcion = el("option", c.nombre);
      opcion.value = c.id;
      selectorCliente.appendChild(opcion);
    }
    $("pedido-direccion").value = listaClientes.length ? listaClientes[0].direccion || "" : "";
    $("pedido-entrega").min = fechaEnDias(2);
    $("pedido-entrega").value = fechaEnDias(3);
    $("pedido-anticipo").value = "";
    $("error-pedido").textContent = "";
    $("lineas-productos").innerHTML = "";
    agregarLinea();
    $("dialogo-pedido").showModal();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

$("pedido-cliente").addEventListener("change", () => {
  const cliente = listaClientes.find((c) => c.id === Number($("pedido-cliente").value));
  $("pedido-direccion").value = cliente ? cliente.direccion || "" : "";
});

$("btn-nuevo-pedido").addEventListener("click", abrirNuevoPedido);
$("btn-agregar-linea").addEventListener("click", agregarLinea);
$("btn-cancelar-pedido").addEventListener("click", () => $("dialogo-pedido").close());

$("form-pedido").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const detalles = [];
  for (const linea of $("lineas-productos").children) {
    const personalizacion = linea.querySelector("input[name=personalizacion]").value.trim();
    detalles.push({
      producto_id: Number(linea.querySelector("select").value),
      cantidad: Number(linea.querySelector("input[name=cantidad]").value),
      personalizacion: personalizacion === "" ? null : personalizacion,
    });
  }
  if (detalles.length === 0) {
    $("error-pedido").textContent = "Agrega al menos un producto";
    return;
  }
  const datos = {
    cliente_id: Number($("pedido-cliente").value),
    fecha_entrega: $("pedido-entrega").value,
    direccion: $("pedido-direccion").value.trim(),
    anticipo: Number($("pedido-anticipo").value),
    detalles: detalles,
  };
  try {
    await llamarApi("/pedidos/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    });
    $("dialogo-pedido").close();
    mostrarMensaje("Pedido creado correctamente");
    cargarPedidos();
  } catch (error) {
    $("error-pedido").textContent = error.message; // por ejemplo: anticipo menor al 50 %
  }
});

// ---------- Filtro por estado ----------
for (const estado of ESTADOS) {
  const opcion = el("option", NOMBRES_ESTADO[estado]);
  opcion.value = estado;
  $("filtro-estado").appendChild(opcion);
}
$("filtro-estado").addEventListener("change", cargarPedidos);

// ---------- Editar un pedido (fecha de entrega, dirección y anticipo) ----------
let editandoPedidoId = null;

async function abrirEditarPedido(id) {
  try {
    const pedido = await llamarApi("/pedidos/" + id);
    editandoPedidoId = id;
    $("titulo-editar-pedido").textContent = "Editar pedido #" + id;
    $("editar-entrega").value = String(pedido.fecha_entrega).slice(0, 10);
    $("editar-direccion").value = pedido.direccion;
    $("editar-anticipo").value = pedido.anticipo;
    $("editar-ayuda").textContent = "Total del pedido: " + dinero(pedido.total) + ". Anticipo mínimo: " + dinero(pedido.total / 2) + ".";
    $("error-editar-pedido").textContent = "";
    $("dialogo-editar-pedido").showModal();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

$("btn-cancelar-editar").addEventListener("click", () => $("dialogo-editar-pedido").close());

$("form-editar-pedido").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const datos = {
    fecha_entrega: $("editar-entrega").value,
    direccion: $("editar-direccion").value.trim(),
    anticipo: Number($("editar-anticipo").value),
  };
  try {
    await llamarApi("/pedidos/" + editandoPedidoId, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    });
    $("dialogo-editar-pedido").close();
    mostrarMensaje("Pedido actualizado correctamente");
    cargarPedidos();
  } catch (error) {
    $("error-editar-pedido").textContent = error.message; // las reglas de fecha y anticipo las valida el servidor
  }
});


// ---------- Cambiar el estado de un pedido (en preparación, entregado, cancelado) ----------
async function cambiarEstadoPedido(id, estado) {
  const textos = {
    en_preparacion: { titulo: "¿Pasar el pedido #" + id + " a preparación?", mensaje: "Indica que ya se empezó a preparar.", si: "Sí, pasar", icono: "confirmar" },
    entregado: { titulo: "¿Marcar el pedido #" + id + " como entregado?", mensaje: "Un pedido entregado ya no se puede editar ni cancelar.", si: "Sí, entregado", icono: "confirmar" },
    cancelado: { titulo: "¿Cancelar el pedido #" + id + "?", mensaje: "Si el pedido ya estaba confirmado, los ingredientes vuelven al inventario. No se puede deshacer.", si: "Sí, cancelar", icono: "alerta" },
  };
  const t = textos[estado];
  const seguro = await confirmar({
    titulo: t.titulo,
    mensaje: t.mensaje,
    textoSi: t.si,
    peligro: estado === "cancelado",
    icono: t.icono,
  });
  if (!seguro) return;
  try {
    await llamarApi("/pedidos/" + id + "/estado", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ estado: estado }),
    });
    mostrarMensaje("Estado del pedido actualizado");
    cargarPedidos();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}