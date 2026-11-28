// ---------- Sección de Pedidos ----------
const ESTADOS = ["pendiente", "confirmado", "en_preparacion", "entregado", "cancelado"];
let nombresClientes = {};
let listaClientes = [];
let catalogoProductos = [];

// Crea un elemento con texto (usa textContent, así que es seguro contra scripts escritos por usuarios)
function el(etiqueta, texto = "", clase = "") {
  const nodo = document.createElement(etiqueta);
  if (texto !== "") nodo.textContent = texto;
  if (clase) nodo.className = clase;
  return nodo;
}

function dinero(valor) {
  return "L " + Number(valor).toFixed(2);
}

function fechaEnDias(dias) {
  const f = new Date();
  f.setDate(f.getDate() + dias);
  const mes = String(f.getMonth() + 1).padStart(2, "0");
  const dia = String(f.getDate()).padStart(2, "0");
  return f.getFullYear() + "-" + mes + "-" + dia;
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

  if (pedidos.length === 0) {
    const fila = el("tr");
    const celda = el("td", "No hay pedidos", "vacio");
    celda.colSpan = 7;
    fila.appendChild(celda);
    cuerpo.appendChild(fila);
    return;
  }

  for (const p of pedidos) {
    const fila = el("tr");
    fila.appendChild(el("td", p.id));
    fila.appendChild(celdaCliente(nombresClientes[p.cliente_id] || "Cliente " + p.cliente_id));
    fila.appendChild(el("td", p.fecha_entrega));
    fila.appendChild(el("td", dinero(p.total)));
    fila.appendChild(el("td", dinero(p.anticipo)));

    const celdaEstado = el("td");
    celdaEstado.appendChild(el("span", p.estado.replace("_", " "), "estado " + p.estado));
    fila.appendChild(celdaEstado);

    const acciones = el("td");
    acciones.appendChild(crearBoton("Ver", "secundario", () => verPedido(p.id)));
    if (p.estado === "pendiente") {
      acciones.appendChild(crearBoton("Confirmar", "exito", () => confirmarPedido(p.id)));
    }
    acciones.appendChild(crearBoton("Eliminar", "peligro solo-admin", () => eliminarPedido(p.id)));
    fila.appendChild(acciones);

    cuerpo.appendChild(fila);
  }
}

// ---------- Detalle de un pedido (con ingredientes necesarios) ----------
async function verPedido(id) {
  try {
    const [pedido, ingredientes] = await Promise.all([
      llamarApi("/pedidos/" + id),
      llamarApi("/pedidos/" + id + "/ingredientes"),
    ]);
    const pendiente = pedido.estado === "pendiente";
    const cont = $("contenido-detalle");
    cont.innerHTML = "";

    cont.appendChild(el("h3", "Pedido #" + pedido.id));
    cont.appendChild(el("p", "Cliente: " + (nombresClientes[pedido.cliente_id] || pedido.cliente_id)));
    cont.appendChild(el("p", "Pedido: " + pedido.fecha_pedido + " · Entrega: " + pedido.fecha_entrega));
    cont.appendChild(el("p", "Dirección: " + pedido.direccion));
    cont.appendChild(el("p",
      "Estado: " + pedido.estado + " · Total: " + dinero (pedido.total) +
      " · Anticipo: " + dinero(pedido.anticipo) + " · Saldo: " + dinero(pedido.total - pedido.anticipo)));

    cont.appendChild(el("h4", "Productos"));
    const lista = el("ul");
    for (const d of pedido.detalles) {
      let texto = d.cantidad + " x " + d.producto + " (" + dinero(d.precio_unitario) + ")";
      if (d.personalizacion) texto += " - " + d.personalizacion;
      lista.appendChild(el("li", texto));
    }
    cont.appendChild(lista);

    cont.appendChild(el("h4", "Ingredientes necesarios"));
    const tabla = el("table");
    const cabecera = el("tr");
    const titulos = pendiente
      ? ["Ingrediente", "Necesario", "Existencia", "¿Alcanza?"]
      : ["Ingrediente", "Necesario"];
    for (const t of titulos) cabecera.appendChild(el("th", t));
    const thead = el("thead");
    thead.appendChild(cabecera);
    tabla.appendChild(thead);

    const tbody = el("tbody");
    for (const i of ingredientes) {
      const fila = el("tr");
      fila.appendChild(el("td", i.ingrediente));
      fila.appendChild(el("td", i.necesario + " " + i.unidad));
      if (pendiente) {
        fila.appendChild(el("td", i.existencia + " " + i.unidad));
        fila.appendChild(el("td", i.alcanza ? "Sí" : "No", i.alcanza ? "ok" : "falta"));
      }
      tbody.appendChild(fila);
    }
    tabla.appendChild(tbody);
    cont.appendChild(tabla);

    if (["confirmado", "en_preparacion", "entregado"].includes(pedido.estado)) {
      cont.appendChild(el("p", "Estos ingredientes ya se descontaron del inventario al confirmar el pedido.", "nota"));
    }
    $("dialogo-detalle").showModal();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

$("btn-cerrar-detalle").addEventListener("click", () => $("dialogo-detalle").close());

// ---------- Confirmar y eliminar ----------
async function confirmarPedido(id) {
  const seguro = confirm("¿Confirmar el pedido " + id + "? Se descontarán los ingredientes del inventario.");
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
  const seguro = confirm("¿Seguro que deseas eliminar el pedido " + id + "? Esta acción no se puede deshacer.");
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
    "Total estimado: " + dinero(total) + " · Anticipo mínimo (50 %): " + dinero(total / 2);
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
  const opcion = el("option", estado.replace("_", " "));
  opcion.value = estado;
  $("filtro-estado").appendChild(opcion);
}
$("filtro-estado").addEventListener("change", cargarPedidos);