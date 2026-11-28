// ---------- Pantalla de inicio (resumen del negocio) ----------
function saludoSegunHora() {
const hora = new Date().getHours();
if (hora < 12) return "Buenos días";
if (hora < 19) return "Buenas tardes";
return "Buenas noches";
}

function tarjeta(icono, titulo, valor, detalle, color) {
const caja = el("div", "", "tarjeta-dato " + color);
caja.appendChild(el("div", icono, "burbuja"));
const texto = el("div");
texto.appendChild(el("span", titulo));
texto.appendChild(el("strong", valor));
texto.appendChild(el("small", detalle));
caja.appendChild(texto);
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

    $("saludo").textContent = saludoSegunHora() + " 👋";
    $("fecha-hoy").textContent = "Resumen de tu repostería · " + fechaLegible(fechaEnDias(0));

    // --- Tarjetas con números clave ---
    const validos = pedidos.filter((p) => p.estado !== "cancelado");
    const activos = pedidos.filter((p) => ["pendiente", "confirmado", "en_preparacion"].includes(p.estado));
    const ventas = validos.reduce((suma, p) => suma + p.total, 0);
    const porCobrar = activos.reduce((suma, p) => suma + (p.total - p.anticipo), 0);

    const tarjetas = $("tarjetas");
    tarjetas.innerHTML = "";
    tarjetas.appendChild(tarjeta("💰", "Ventas totales", dinero(ventas), validos.length + " pedidos válidos", "rosa"));
    tarjetas.appendChild(tarjeta("📦", "Pedidos activos", activos.length, "Pendientes, confirmados y en preparación", "ambar"));
    tarjetas.appendChild(tarjeta("🧾", "Saldo por cobrar", dinero(porCobrar), "De los pedidos activos", "azul"));
    tarjetas.appendChild(tarjeta("👥", "Clientes", clientes.length, "Registrados en el sistema", "verde"));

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
    const celdaEstado = el("td");
    celdaEstado.appendChild(etiquetaEstado(p.estado));
    fila.appendChild(celdaEstado);
    cuerpo.appendChild(fila);
    }
} catch (error) {
    mostrarMensaje(error.message, "error");
}
}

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