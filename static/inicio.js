// ---------- Pantalla de inicio (resumen del negocio) ----------
const ESTADOS_ACTIVOS = ["pendiente", "confirmado", "en_preparacion"];
let datosInicio = null; // se guardan para reutilizarlos en las páginas de detalle

let temporizadorAvisos = null;

function actualizarAvisoPedidos(pedidos) {
  const aviso = $("aviso-pedidos-pendientes");
  const pendientes = pedidos.filter((p) => p.estado === "pendiente").length;

  aviso.innerHTML = "";

  if (pendientes === 0) {
    aviso.classList.add("oculto");
    return;
  }

  aviso.classList.remove("oculto");

  const texto = el(
    "span",
    pendientes === 1
      ? "Hay 1 pedido pendiente de revisión."
      : `Hay ${pendientes} pedidos pendientes de revisión.`
  );

  const boton = el("button", "Ver pedidos");
  boton.type = "button";
  boton.addEventListener("click", () => cambiarSeccion("pedidos"));

  aviso.append(texto, boton);
}

async function revisarPedidosPendientes() {
  if (seccion !== "inicio") return;

  try {
    const pedidos = await llamarApi("/pedidos/");
    actualizarAvisoPedidos(pedidos);
  } catch (error) {
    console.error("No se pudo actualizar el aviso de pedidos:", error);
  }
}

function saludoSegunHora() {
  const hora = new Date().getHours();
  if (hora < 12) return "Buenos días";
  if (hora < 19) return "Buenas tardes";
  return "Buenas noches";
}

function suma(lista, funcion) {
  return lista.reduce((acum, elemento) => acum + funcion(elemento), 0);
}

function tarjeta(icono, titulo, valor, detalle, color, alPresionar) {
  const caja = el("div", "", "tarjeta-dato clicable " + color);
  const burbuja = el("div", "", "burbuja");
  burbuja.innerHTML = ICONOS[icono]; // icono propio del sistema
  caja.appendChild(burbuja);
  const texto = el("div");
  texto.appendChild(el("span", titulo));
  texto.appendChild(el("strong", valor));
  texto.appendChild(el("small", detalle));
  texto.appendChild(el("em", "Ver detalle →", "ver-mas"));
  caja.appendChild(texto);
  caja.addEventListener("click", alPresionar);
  return caja;
}

async function cargarInicio() {
  try {
    const [pedidos, clientes, ingredientes] = await Promise.all([
      llamarApi("/pedidos/"),
      llamarApi("/clientes/"),
      llamarApi("/ingredientes/"),
    ]);
    const nombres = {};
    for (const c of clientes) nombres[c.id] = c.nombre;
    datosInicio = { pedidos, clientes, ingredientes, nombres };
    actualizarAvisoPedidos(pedidos);

if (temporizadorAvisos) clearInterval(temporizadorAvisos);

temporizadorAvisos = setInterval(revisarPedidosPendientes, 30000);

    $("saludo").textContent = saludoSegunHora();
    $("fecha-hoy").textContent = "Resumen de tu repostería · " + fechaLegible(fechaEnDias(0));

    // --- Tarjetas con números clave (cada una abre su página de detalle) ---
    const validos = pedidos.filter((p) => p.estado !== "cancelado");
    const activos = pedidos.filter((p) => ESTADOS_ACTIVOS.includes(p.estado));
    const ventas = suma(validos, (p) => p.total);
    const porCobrar = suma(activos, (p) => p.total - p.anticipo);

    const tarjetas = $("tarjetas");
    tarjetas.innerHTML = "";
    tarjetas.appendChild(tarjeta("ventas", "Total de pedidos no cancelados", dinero(ventas), validos.length + " pedidos válidos", "rosa", () => abrirDetalle("ventas")));
    tarjetas.appendChild(tarjeta("activos", "Pedidos activos", activos.length, "Pendientes, confirmados y en preparación", "ambar", () => abrirDetalle("activos")));
    tarjetas.appendChild(tarjeta("cobrar", "Saldo por cobrar", dinero(porCobrar), "De los pedidos activos", "azul", () => abrirDetalle("cobrar")));
    tarjetas.appendChild(tarjeta("clientes", "Clientes", clientes.length, "Registrados en el sistema", "verde", () => abrirDetalle("clientes")));

    // --- Próximas entregas (lo más importante del día a día) ---
    const lista = $("lista-entregas");
    lista.innerHTML = "";
    const proximas = [...activos].sort((a, b) => a.fecha_entrega.localeCompare(b.fecha_entrega)).slice(0, 5);
    if (proximas.length === 0) lista.appendChild(el("p", "No hay entregas pendientes", "vacio-panel"));
    for (const p of proximas) {
      const [anio, mes, dia] = p.fecha_entrega.slice(0, 10).split("-").map(Number);
      const meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
      const cuando = textoDias(p.fecha_entrega);
      const fila = el("div", "", "entrega");
      const fecha = el("div", "", "fecha-caja" + (cuando.urgente ? " urgente" : ""));
      fecha.appendChild(el("strong", dia));
      fecha.appendChild(el("span", meses[mes - 1]));
      const info = el("div", "", "entrega-info");
      info.appendChild(el("strong", nombres[p.cliente_id] || "Cliente " + p.cliente_id));
      info.appendChild(el("small", "Pedido #" + p.id + " · " + dinero(p.total)));
      const lado = el("div", "", "entrega-lado");
      lado.appendChild(etiquetaEstado(p.estado));
      lado.appendChild(el("small", cuando.texto, cuando.urgente ? "falta" : ""));
      fila.append(fecha, info, lado);
      lista.appendChild(fila);
    }

    // --- Pedidos por estado (barras de colores) ---
    const panelEstados = $("panel-estados");
    panelEstados.innerHTML = "";
    for (const estado of ESTADOS) {
      const cantidad = pedidos.filter((p) => p.estado === estado).length;
      const porcentaje = pedidos.length ? (cantidad / pedidos.length) * 100 : 0;
      const fila = el("div", "", "barra-fila");
      const rotulo = el("div", "", "barra-rotulo");
      rotulo.appendChild(el("span", NOMBRES_ESTADO[estado]));
      rotulo.appendChild(el("strong", cantidad));
      const pista = el("div", "", "barra-pista");
      const relleno = el("div", "", "barra-relleno " + estado);
      relleno.style.width = porcentaje + "%";
      pista.appendChild(relleno);
      fila.append(rotulo, pista);
      panelEstados.appendChild(fila);
    }

    // --- Ingredientes con menos existencia ---
    const panelIng = $("panel-ingredientes");
    panelIng.innerHTML = "";
    const ordenados = [...ingredientes].sort((a, b) => a.existencia - b.existencia).slice(0, 5);
    const mayor = Math.max(...ingredientes.map((i) => i.existencia), 1);
    for (const ing of ordenados) {
      const bajo = ing.existencia <= 2;
      const fila = el("div", "", "barra-fila");
      const rotulo = el("div", "", "barra-rotulo");
      rotulo.appendChild(el("span", ing.nombre));
      rotulo.appendChild(el("strong", ing.existencia + " " + ing.unidad, bajo ? "falta" : ""));
      const pista = el("div", "", "barra-pista");
      const relleno = el("div", "", "barra-relleno " + (bajo ? "cancelado" : "confirmado"));
      relleno.style.width = Math.max((ing.existencia / mayor) * 100, 3) + "%";
      pista.appendChild(relleno);
      fila.append(rotulo, pista);
      panelIng.appendChild(fila);
    }

    // --- Pedidos recientes ---
    const cuerpo = $("filas-recientes");
    cuerpo.innerHTML = "";
    const recientes = [...pedidos].sort((a, b) => b.id - a.id).slice(0, 5);
    for (const p of recientes) {
      const fila = el("tr");
      fila.appendChild(el("td", "#" + p.id));
      fila.appendChild(celdaCliente(nombres[p.cliente_id] || "Cliente " + p.cliente_id));
      fila.appendChild(el("td", fechaLegible(p.fecha_entrega)));
      fila.appendChild(el("td", dinero(p.total), "dinero num"));
      fila.appendChild(celdaEstado(p.estado));
      cuerpo.appendChild(fila);
    }
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

// ---------- Páginas de detalle (se abren desde las tarjetas) ----------
function celdaEstado(estado) {
  const celda = el("td");
  celda.appendChild(etiquetaEstado(estado));
  return celda;
}

function nombreDe(pedido) {
  return datosInicio.nombres[pedido.cliente_id] || "Cliente " + pedido.cliente_id;
}

// Texto como "en 3 días" o "vencido hace 2 días"
function textoDias(fecha) {
  const [anio, mes, dia] = fecha.slice(0, 10).split("-").map(Number);
  const hoy = new Date();
  const inicioHoy = new Date(hoy.getFullYear(), hoy.getMonth(), hoy.getDate());
  const dias = Math.round((new Date(anio, mes - 1, dia) - inicioHoy) / 86400000);
  if (dias < 0) return { texto: "Vencido hace " + Math.abs(dias) + (dias === -1 ? " día" : " días"), urgente: true };
  if (dias === 0) return { texto: "Hoy", urgente: true };
  if (dias === 1) return { texto: "Mañana", urgente: true };
  return { texto: "En " + dias + " días", urgente: false };
}

function celdaDias(fecha) {
  const [anio, mes, dia] = fecha.slice(0, 10).split("-").map(Number);
  const hoy = new Date();
  const inicioHoy = new Date(hoy.getFullYear(), hoy.getMonth(), hoy.getDate());
  const dias = Math.round((new Date(anio, mes - 1, dia) - inicioHoy) / 86400000);
  if (dias === 0) return el("td", "Hoy", "ok");
  if (dias === 1) return el("td", "Mañana", "ok");
  if (dias > 1) return el("td", "En " + dias + " días");
  return el("td", "Vencido hace " + Math.abs(dias) + " días", "falta");
}

function abrirDetalle(tipo) {
  const { pedidos, clientes } = datosInicio;
  const validos = pedidos.filter((p) => p.estado !== "cancelado");
  const activos = pedidos.filter((p) => ESTADOS_ACTIVOS.includes(p.estado));
  let titulo, subtitulo, resumen, columnas, filas;

  if (tipo === "ventas") {
    const total = suma(validos, (p) => p.total);
    const anticipos = suma(validos, (p) => p.anticipo);
    titulo = "Total de pedidos no cancelados";
    subtitulo = "Todos los pedidos que no están cancelados";
    resumen = [
      ["Total de pedidos no cancelados", dinero(total)],
      ["Anticipos registrados", dinero(anticipos)],
      ["Saldo pendiente", dinero(total - anticipos)],
      ["Pedidos válidos", validos.length],
    ];
    columnas = ["ID", "Cliente", "Entrega", "Total", "Anticipo", "Saldo", "Estado"];
    filas = [...validos].sort((a, b) => b.total - a.total).map((p) => [
      el("td", "#" + p.id), celdaCliente(nombreDe(p)), el("td", fechaLegible(p.fecha_entrega)),
      el("td", dinero(p.total), "dinero num"), el("td", dinero(p.anticipo), "dinero num"),
      el("td", dinero(p.total - p.anticipo), "dinero num"), celdaEstado(p.estado),
    ]);
  } else if (tipo === "activos") {
    titulo = "Pedidos activos";
    subtitulo = "Pendientes, confirmados y en preparación, ordenados por fecha de entrega";
    resumen = ESTADOS_ACTIVOS.map((estado) => [NOMBRES_ESTADO[estado], activos.filter((p) => p.estado === estado).length]);
    columnas = ["ID", "Cliente", "Entrega", "Faltan", "Total", "Estado"];
    filas = [...activos].sort((a, b) => a.fecha_entrega.localeCompare(b.fecha_entrega)).map((p) => [
      el("td", "#" + p.id), celdaCliente(nombreDe(p)), el("td", fechaLegible(p.fecha_entrega)),
      celdaDias(p.fecha_entrega), el("td", dinero(p.total), "dinero num"), celdaEstado(p.estado),
    ]);
  } else if (tipo === "cobrar") {
    const conSaldo = activos.filter((p) => p.total - p.anticipo > 0).sort((a, b) => (b.total - b.anticipo) - (a.total - a.anticipo));
    titulo = "Saldo por cobrar";
    subtitulo = "Lo que falta cobrar de los pedidos activos, de mayor a menor";
    resumen = [
      ["Saldo por cobrar", dinero(suma(conSaldo, (p) => p.total - p.anticipo))],
      ["Pedidos con saldo", conSaldo.length],
      ["Anticipos registrados", dinero(suma(activos, (p) => p.anticipo))],
    ];
    columnas = ["ID", "Cliente", "Entrega", "Total", "Anticipo", "Saldo", "Estado"];
    filas = conSaldo.map((p) => [
      el("td", "#" + p.id), celdaCliente(nombreDe(p)), el("td", fechaLegible(p.fecha_entrega)),
      el("td", dinero(p.total), "dinero num"), el("td", dinero(p.anticipo), "dinero num"),
      el("td", dinero(p.total - p.anticipo), "dinero num"), celdaEstado(p.estado),
    ]);
  } else {
    const resumenClientes = clientes.map((c) => {
      const suyos = pedidos.filter((p) => p.cliente_id === c.id);
      return { cliente: c, cantidad: suyos.length, comprado: suma(suyos.filter((p) => p.estado !== "cancelado"), (p) => p.total) };
    }).sort((a, b) => b.comprado - a.comprado);
    const conPedidos = resumenClientes.filter((r) => r.cantidad > 0).length;
    const mayorTotal = resumenClientes.length ? resumenClientes[0].comprado : 0;
    const mejoresClientes = resumenClientes
      .filter((r) => r.comprado > 0 && Math.round(r.comprado * 100) === Math.round(mayorTotal * 100))
      .map((r) => r.cliente.nombre);
    const textoMejoresClientes = mejoresClientes.length ? mejoresClientes.join(" y ") : "-";
    titulo = "Clientes";
    subtitulo = "Clientes registrados y sus pedidos no cancelados";
    resumen = [
      ["Clientes registrados", clientes.length],
      ["Clientes con pedidos registrados", conPedidos],
      ["Clientes con mayor total de pedidos", textoMejoresClientes],
    ];
    columnas = ["Cliente", "Teléfono", "Pedidos", "Total de pedidos no cancelados"];
    filas = resumenClientes.map((r) => [
      celdaCliente(r.cliente.nombre), el("td", r.cliente.telefono), el("td", r.cantidad),
      el("td", dinero(r.comprado), "dinero num"),
    ]);
  }

  $("detalle-titulo").textContent = titulo;
  $("detalle-subtitulo").textContent = subtitulo;

  const contResumen = $("detalle-resumen");
  contResumen.innerHTML = "";
  for (const [rotulo, valor] of resumen) contResumen.appendChild(dato(rotulo, valor));

  const cabecera = $("detalle-encabezado");
  cabecera.innerHTML = "";
  const filaTitulos = el("tr");
  for (const nombre of columnas) {
    filaTitulos.appendChild(el("th", nombre, ["Total", "Anticipo", "Saldo", "Total de pedidos no cancelados"].includes(nombre) ? "num" : ""));
  }
  cabecera.appendChild(filaTitulos);

  const cuerpo = $("detalle-filas");
  cuerpo.innerHTML = "";
  if (filas.length === 0) {
    const fila = el("tr");
    const celda = el("td", "No hay registros para mostrar", "vacio");
    celda.colSpan = columnas.length;
    fila.appendChild(celda);
    cuerpo.appendChild(fila);
  }
  for (const celdas of filas) {
    const fila = el("tr");
    for (const c of celdas) fila.appendChild(c);
    cuerpo.appendChild(fila);
  }

  $("vista-inicio").classList.add("oculto");
  $("vista-detalle").classList.remove("oculto");
  window.scrollTo(0, 0);
}

$("btn-volver-inicio").addEventListener("click", () => {
  $("vista-detalle").classList.add("oculto");
  $("vista-inicio").classList.remove("oculto");
});

// ---------- Exportar CSV y respaldo ----------
async function descargarCsv() {
  try {
    // fetch (y no un enlace) porque la ruta necesita el token en la cabecera
    const respuesta = await fetch("/reportes/pedidos/csv", {
      headers: { Authorization: "Bearer " + token },
    });
    if (!respuesta.ok) throw new Error("No se pudo generar el CSV");
    const archivo = await respuesta.blob();
    const enlace = document.createElement("a");
    enlace.href = URL.createObjectURL(archivo);
    enlace.download = "pedidos.csv";
    enlace.click();
    URL.revokeObjectURL(enlace.href);
    mostrarMensaje("CSV descargado correctamente");
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

async function respaldarAhora() {
  try {
    const respuesta = await llamarApi("/respaldos/", { method: "POST" });
    mostrarMensaje(respuesta.mensaje || "Respaldo iniciado en segundo plano");
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

$("btn-csv").addEventListener("click", descargarCsv);
$("btn-respaldo").addEventListener("click", respaldarAhora);
// Enlaces de los paneles de Inicio
$("ir-pedidos").addEventListener("click", () => cambiarSeccion("pedidos"));
$("ir-ingredientes").addEventListener("click", () => cambiarSeccion("ingredientes"));
