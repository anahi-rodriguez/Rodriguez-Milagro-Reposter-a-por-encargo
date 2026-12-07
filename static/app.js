// ---------- Iconos del sistema (SVG de línea, mismo estilo en todo el dashboard) ----------
// Son textos fijos escritos aquí, nunca datos de usuarios, por eso se pueden insertar con innerHTML.
const _svg = (trazos) =>
  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + trazos + "</svg>";
const ICONOS = {
  inicio: _svg('<path d="M3 11.5 12 4l9 7.5"/><path d="M5.5 10v10h13V10"/><path d="M10 20v-5h4v5"/>'),
  pedidos: _svg('<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="m3 8 9 5 9-5"/><path d="M12 13v8"/>'),
  clientes: _svg('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 2.9-5.5 6.5-5.5s6.5 1.9 6.5 5.5"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8"/><path d="M18 14.9c2 .7 3.5 2.4 3.5 5.1"/>'),
  productos: _svg('<path d="M4 20h16v-6.5a2.5 2.5 0 0 0-2.5-2.5h-11A2.5 2.5 0 0 0 4 13.5z"/><path d="M4 15.5c2 1.3 3.7 1.3 5.3 0s3.4-1.3 5.4 0 3.2 1.2 5.3 0"/><path d="M12 11V7"/><path d="M12 4c.9.9.9 2 0 3-.9-1-.9-2.100 0-3z"/>'),
  ingredientes: _svg('<path d="M9 3h6v3H9z"/><path d="M7 6h10l1 3v11a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V9z"/><path d="M6 13h12"/>'),
  ventas: _svg('<circle cx="12" cy="12" r="9"/><path d="M12 7v10"/><path d="M14.6 9.4c-.4-.9-1.400-1.400-2.600-1.400-1.500 0-2.600.8-2.600 1.900s1 1.600 2.600 2 2.600.9 2.600 2-1.100 1.900-2.600 1.900c-1.300 0-2.300-.6-2.700-1.500"/>'),
  activos: _svg('<rect x="4" y="3" width="16" height="18" rx="2.500"/><path d="M8 8h8M8 12h8M8 16h5"/>'),
  cobrar: _svg('<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9.500 8h5M9.500 12h5"/>'),
  eliminar: _svg('<path d="M4 7h16"/><path d="M9 7V4h6v3"/><path d="M6 7l1 13h10l1-13"/><path d="M10 11v5M14 11v5"/>'),
  confirmar: _svg('<circle cx="12" cy="12" r="9"/><path d="m8 12.500 2.700 2.700L16 9.500"/>'),
  alerta: _svg('<path d="M12 3 2.500 20h19z"/><path d="M12 10v4.500M12 17.500v.1"/>'),
  descargar: _svg('<path d="M12 4v11"/><path d="m7.500 11 4.500 4.500 4.500-4.500"/><path d="M5 20h14"/>'),
  respaldo: _svg('<path d="M5 4h11l3 3v13H5z"/><path d="M8 4v5h7V4"/><path d="M8 20v-6h8v6"/>'),
  buscar: _svg('<circle cx="11" cy="11" r="6.500"/><path d="m16 16 4.500 4.500"/>'),
  recetas: _svg('<path d="M5 4.500A1.500 1.500 0 0 1 6.500 3H19v15H6.500A1.500 1.500 0 0 0 5 19.500z"/><path d="M5 19.500A1.500 1.500 0 0 0 6.500 21H19v-3"/><path d="M9 8h6M9 12h4"/>'),
  salir: _svg('<path d="M10 21H5V3h5"/><path d="m16 16.500 4.500-4.500L16 7.500"/><path d="M20.500 12H9"/>'),
};

// ---------- Configuración de cada sección ----------
const SECCIONES = {
  inicio: { titulo: "Inicio", icono: "inicio", grupo: "General" },
  pedidos: { titulo: "Pedidos", icono: "pedidos", grupo: "Ventas y clientes" },
  clientes: {
    titulo: "Clientes",
    icono: "clientes",
    grupo: "Ventas y clientes",
    conAvatar: true,
    descripcion: "Personas que realizan encargos",
    singular: "cliente",
    ruta: "/clientes/",
    campos: [
      { nombre: "nombre", etiqueta: "Nombre", tipo: "text", requerido: true },
      { nombre: "telefono", etiqueta: "Teléfono", tipo: "text", requerido: true },
      { nombre: "correo", etiqueta: "Correo", tipo: "email" },
      { nombre: "direccion", etiqueta: "Dirección", tipo: "text" },
    ],
  },
    productos: {
    titulo: "Productos",
    icono: "productos",
    grupo: "Catálogo e inventario",
    descripcion: "Catálogo de pasteles, postres y más",
    soloAdminEscribe: true,
    singular: "producto",
    ruta: "/productos/",
    campos: [
      { nombre: "nombre", etiqueta: "Nombre", tipo: "text", requerido: true },
      {
        nombre: "tipo", etiqueta: "Tipo", tipo: "select", requerido: true, formato: "tipo",
        opciones: ["pastel", "cupcake", "galleta", "postre", "otro"],
      },
      { nombre: "precio_base", etiqueta: "Precio base (L)", tipo: "number", paso: "0.01", requerido: true, formato: "dinero" },
      { nombre: "dias_preparacion", etiqueta: "Días de preparación", tipo: "number", paso: "1", requerido: true, formato: "dias" },
    ],
  },
  recetas: { titulo: "Recetas", icono: "recetas", grupo: "Catálogo e inventario" },
  ingredientes: {
    titulo: "Ingredientes",
    icono: "ingredientes",
    grupo: "Catálogo e inventario",
    descripcion: "Inventario de insumos disponibles",
    soloAdminEscribe: true,
    singular: "ingrediente",
    ruta: "/ingredientes/",
    campos: [
      { nombre: "nombre", etiqueta: "Nombre", tipo: "text", requerido: true },
      { nombre: "unidad", etiqueta: "Unidad", tipo: "text", requerido: true },
      { nombre: "existencia", etiqueta: "Existencia", tipo: "number", paso: "any", requerido: true, formato: "existencia" },
    ],
  },
};

// ---------- Estado ----------
let token = sessionStorage.getItem("token");
let rolActual = null;
let seccion = "clientes";
let catalogoIngredientes = [];
let registros = [];
let editandoId = null;
let temporizadorBusqueda = null;
let temporizadorMensaje = null;

const $ = (id) => document.getElementById(id);

// ---------- Mensajes de éxito o error ----------
function mostrarMensaje(texto, tipo = "exito") {
  const caja = $("mensaje");
  caja.textContent = texto;
  caja.className = "mensaje " + tipo;
  clearTimeout(temporizadorMensaje);
  temporizadorMensaje = setTimeout(() => caja.classList.add("oculto"), tipo === "error" ? 7000 : 4000);
}

// ---------- Ventana de confirmación propia (reemplaza a confirm() del navegador) ----------
// Devuelve una promesa: true si la persona acepta, false si cancela o presiona Esc
function confirmar({ titulo, mensaje, textoSi = "Aceptar", peligro = false, icono = "alerta" }) {
  return new Promise((resolver) => {
    const ventana = $("dialogo-confirmar");
    const iconoCaja = $("confirmar-icono");
    iconoCaja.innerHTML = ICONOS[icono] || ICONOS.alerta;
    iconoCaja.className = "icono-confirmar " + (peligro ? "rojo" : icono === "confirmar" ? "verde" : "");
    $("confirmar-titulo").textContent = titulo;
    $("confirmar-texto").textContent = mensaje;
    const botonSi = $("confirmar-si");
    botonSi.textContent = textoSi;
    botonSi.className = peligro ? "peligro" : "";
    ventana.returnValue = "";
    ventana.addEventListener("close", () => resolver(ventana.returnValue === "si"), { once: true });
    ventana.showModal();
  });
}

// Lee el rol que viene dentro del token. Es solo para mostrar u ocultar botones:
// la seguridad real la hace el servidor.
function leerToken() {
  try {
    const carga = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    return JSON.parse(decodeURIComponent(escape(atob(carga))));
  } catch {
    return {};
  }
}

function leerRol() {
  return rolActual;
}

// ---------- Comunicación con la API ----------
function textoDeError(datos) {
  if (!datos || !datos.detail) return "Ocurrió un error inesperado";
  if (typeof datos.detail === "string") return datos.detail;
  // Errores de validación de Pydantic (422): una lista de problemas
  return datos.detail.map((d) => d.loc[d.loc.length - 1] + ": " + d.msg).join("; ");
}

async function llamarApi(ruta, opciones = {}) {
  const cabeceras = { ...(opciones.headers || {}) };
  if (token) cabeceras["Authorization"] = "Bearer " + token;

  const respuesta = await fetch(ruta, { ...opciones, headers: cabeceras });

  if (respuesta.status === 401 && ruta !== "/auth/login") {
    cerrarSesion();
    throw new Error("Tu sesión expiró. Inicia sesión de nuevo.");
  }
  const datos = await respuesta.json().catch(() => null);
  if (!respuesta.ok) throw new Error(textoDeError(datos));
  return datos;
}

// ---------- Login y sesión ----------
function mostrarLogin() {
  $("pantalla-login").classList.remove("oculto");
  $("pantalla-app").classList.add("oculto");
}

function mostrarApp(usuarioAutorizado) {
  if (!usuarioAutorizado || !["admin", "empleado"].includes(usuarioAutorizado.rol)) {
    throw new Error("El panel esta disponible solo para cuentas del personal.");
  }
  rolActual = usuarioAutorizado.rol;
  $("pantalla-login").classList.add("oculto");
  $("pantalla-app").classList.remove("oculto");
  const rol = usuarioAutorizado.rol;
  const nombreUsuario = usuarioAutorizado.username || "Usuario";
  document.body.dataset.rol = rol;
  $("usuario-nombre").textContent = nombreUsuario;
  $("usuario-rol").textContent = rol === "admin" ? "Administrador" : "Empleado";
  $("usuario-avatar").textContent = nombreUsuario.charAt(0).toUpperCase();
  cambiarSeccion("inicio");
}
function cerrarSesion() {
  token = null;
  rolActual = null;
  sessionStorage.removeItem("token");
  mostrarLogin();
}

$("form-login").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  try {
    const cuerpo = new URLSearchParams({
      username: $("login-usuario").value,
      password: $("login-clave").value,
    });
    const datos = await llamarApi("/auth/login", { method: "POST", body: cuerpo });
    token = datos.access_token;
    const usuario = await llamarApi("/auth/me");
    if (!usuario || !["admin", "empleado"].includes(usuario.rol)) {
      token = null;
      sessionStorage.removeItem("token");
      mostrarLogin();
      throw new Error("El panel esta disponible solo para cuentas del personal.");
    }
    sessionStorage.setItem("token", token);
    $("login-clave").value = "";
    mostrarApp(usuario);
  } catch (error) {
    token = null;
    rolActual = null;
    sessionStorage.removeItem("token");
    $("login-clave").value = "";
    mostrarLogin();
    mostrarMensaje(error.message, "error");
  }
});
$("btn-salir").addEventListener("click", cerrarSesion);

// ---------- Menú y listado ----------
function dibujarMenu() {
  const menu = $("menu");
  menu.innerHTML = "";

  // Se agrupan las secciones por bloque (General, Ventas y clientes, Catálogo e inventario)
  const bloques = [];
  for (const clave in SECCIONES) {
    const nombreBloque = SECCIONES[clave].grupo;
    let bloque = bloques.find((b) => b.nombre === nombreBloque);
    if (!bloque) {
      bloque = { nombre: nombreBloque, claves: [] };
      bloques.push(bloque);
    }
    bloque.claves.push(clave);
  }

  for (const bloque of bloques) {
    const titulo = document.createElement("div");
    titulo.className = "menu-grupo";
    titulo.textContent = bloque.nombre;
    menu.appendChild(titulo);

    for (const clave of bloque.claves) {
      const boton = document.createElement("button");
      boton.className = "menu-item" + (clave === seccion ? " activo" : "");
      boton.innerHTML = ICONOS[SECCIONES[clave].icono]; // icono propio del sistema
      const texto = document.createElement("span");
      texto.textContent = SECCIONES[clave].titulo;
      boton.appendChild(texto);
      boton.addEventListener("click", () => cambiarSeccion(clave));
      menu.appendChild(boton);
    }
  }
}

function cambiarSeccion(clave) {
  seccion = clave;
  for (const vista of ["vista-tabla", "vista-pedidos", "vista-inicio", "vista-detalle", "vista-recetas"]) $(vista).classList.add("oculto");
  dibujarMenu();

  if (clave !== "inicio" && temporizadorAvisos) {
  clearInterval(temporizadorAvisos);
  temporizadorAvisos = null;
}

  if (clave === "inicio") {
    $("vista-inicio").classList.remove("oculto");
    cargarInicio();
    return;
  }
  if (clave === "pedidos") {
    $("vista-pedidos").classList.remove("oculto");
    cargarPedidos();
    return;
  }
  if (clave === "recetas") {
    $("vista-recetas").classList.remove("oculto");
    cargarRecetas();
    return;
  }
  $("vista-tabla").classList.remove("oculto");
  $("buscador").value = "";
  $("titulo").textContent = SECCIONES[clave].titulo;
  $("subtitulo-vista").textContent = SECCIONES[clave].descripcion;
  $("btn-nuevo").classList.toggle("solo-admin", Boolean(SECCIONES[clave].soloAdminEscribe));
  cargarLista();
}

async function cargarLista() {
  const config = SECCIONES[seccion];
  const texto = $("buscador").value.trim();
  const ruta = texto ? config.ruta + "?buscar=" + encodeURIComponent(texto) : config.ruta;
  try {
    registros = await llamarApi(ruta);
    dibujarTabla();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function agregarCelda(fila, texto) {
  const celda = document.createElement("td");
  celda.textContent = texto; // textContent evita que se ejecute HTML o scripts escritos por un usuario
  fila.appendChild(celda);
}

function crearBoton(texto, clase, accion) {
  const boton = document.createElement("button");
  boton.textContent = texto;
  boton.className = clase;
  boton.addEventListener("click", accion);
  return boton;
}

// Celda de una tabla según el tipo de dato: etiquetas, dinero, días, existencia baja, avatar
function celdaDeCampo(config, campo, registro) {
  const valor = registro[campo.nombre] ?? "";
  if (config.conAvatar && campo.nombre === "nombre") return celdaCliente(valor);

  const celda = document.createElement("td");
  if (campo.formato === "tipo") {
    const etiqueta = document.createElement("span");
    etiqueta.className = "etiqueta-tipo " + valor;
    etiqueta.textContent = valor;
    celda.appendChild(etiqueta);
  } else if (campo.formato === "dinero") {
    celda.className = "dinero";
    celda.textContent = dinero(valor);
  } else if (campo.formato === "dias") {
    const chip = document.createElement("span");
    chip.className = "chip-dias";
    chip.textContent = valor + (Number(valor) === 1 ? " día" : " días");
    celda.appendChild(chip);
  } else if (campo.formato === "existencia") {
    celda.textContent = valor;
    if (Number(valor) <= 2) celda.className = "existencia-baja";
  } else {
    celda.textContent = valor; // textContent evita que se ejecute HTML escrito por un usuario
  }
  return celda;
}

function dibujarTabla() {
  const config = SECCIONES[seccion];
  // Si el empleado no puede editar ni borrar en esta sección, no mostramos la columna Acciones
  const conAcciones = !(config.soloAdminEscribe && document.body.dataset.rol === "empleado");

  const titulos = ["ID", ...config.campos.map((c) => c.etiqueta)];
  if (conAcciones) titulos.push("Acciones");

  const encabezado = $("encabezado");
  encabezado.innerHTML = "";
  const filaTitulos = document.createElement("tr");
  for (const nombre of titulos) {
    const th = document.createElement("th");
    th.textContent = nombre;
    filaTitulos.appendChild(th);
  }
  encabezado.appendChild(filaTitulos);

  const cuerpo = $("filas");
  cuerpo.innerHTML = "";

  if (registros.length === 0) {
    const fila = document.createElement("tr");
    const celda = document.createElement("td");
    celda.colSpan = titulos.length;
    celda.textContent = "No hay registros";
    celda.className = "vacio";
    fila.appendChild(celda);
    cuerpo.appendChild(fila);
    return;
  }

  for (const registro of registros) {
    const fila = document.createElement("tr");
    agregarCelda(fila, registro.id, "col-id");
    for (const campo of config.campos) {
      fila.appendChild(celdaDeCampo(config, campo, registro));
    }
    if (conAcciones) {
      const acciones = document.createElement("td");
      acciones.appendChild(crearBoton("Editar", "secundario", () => abrirFormulario(registro)));
      acciones.appendChild(crearBoton("Eliminar", "peligro solo-admin", () => eliminar(registro.id)));
      fila.appendChild(acciones);
    }
    cuerpo.appendChild(fila);
  }
}

// ---------- Búsqueda ----------
$("buscador").addEventListener("input", () => {
  clearTimeout(temporizadorBusqueda);
  temporizadorBusqueda = setTimeout(cargarLista, 300); // espera 0.3 s después de dejar de escribir
});

// ---------- Crear y editar ----------
function abrirFormulario(registro = null) {
  const config = SECCIONES[seccion];
  editandoId = registro ? registro.id : null;
  $("titulo-form").textContent = (registro ? "Editar " : "Nuevo ") + config.singular;
  $("error-form").textContent = "";

  const contenedor = $("campos");
  contenedor.innerHTML = "";
  for (const campo of config.campos) {
    const etiqueta = document.createElement("label");
    etiqueta.textContent = campo.etiqueta;

    let entrada;
    if (campo.tipo === "select") {
      entrada = document.createElement("select");
      for (const opcion of campo.opciones) {
        const o = document.createElement("option");
        o.value = opcion;
        o.textContent = opcion;
        entrada.appendChild(o);
      }
    } else {
      entrada = document.createElement("input");
      entrada.type = campo.tipo;
      if (campo.paso) entrada.step = campo.paso;
    }
    entrada.name = campo.nombre;
    entrada.required = Boolean(campo.requerido);
    if (registro && registro[campo.nombre] != null) entrada.value = registro[campo.nombre];

    etiqueta.appendChild(entrada);
    contenedor.appendChild(etiqueta);
  }
  $("dialogo").showModal();
}

$("btn-nuevo").addEventListener("click", () => abrirFormulario());
$("btn-cancelar").addEventListener("click", () => $("dialogo").close());

$("form-registro").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const config = SECCIONES[seccion];

  const datos = {};
  for (const campo of config.campos) {
    const valor = evento.target.elements[campo.nombre].value.trim();
    if (campo.tipo === "number") datos[campo.nombre] = Number(valor);
    else datos[campo.nombre] = valor === "" && !campo.requerido ? null : valor;
  }

  const editando = editandoId !== null;
  const ruta = editando ? config.ruta + editandoId : config.ruta;
  try {
    await llamarApi(ruta, {
      method: editando ? "PUT" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    });
    $("dialogo").close();
    mostrarMensaje(editando ? "Registro actualizado correctamente" : "Registro creado correctamente");
    cargarLista();
  } catch (error) {
    $("error-form").textContent = error.message; // el aviso va dentro de la ventana, que tapa al resto
  }
});

// ---------- Eliminar (con confirmación) ----------
async function eliminar(id) {
  const config = SECCIONES[seccion];
  const seguro = await confirmar({
    titulo: "¿Eliminar " + config.singular + "?",
    mensaje: "Esta acción no se puede deshacer.",
    textoSi: "Sí, eliminar",
    peligro: true,
    icono: "eliminar",
  });
  if (!seguro) return;
  try {
    const respuesta = await llamarApi(config.ruta + id, { method: "DELETE" });
    mostrarMensaje(respuesta.mensaje);
    cargarLista();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

// ---------- Inicio ----------
window.addEventListener("load", async () => {
  if (!token) {
    mostrarLogin();
    return;
  }
  try {
    const usuario = await llamarApi("/auth/me");
    if (!usuario || !["admin", "empleado"].includes(usuario.rol)) {
      throw new Error("El panel esta disponible solo para cuentas del personal.");
    }
    mostrarApp(usuario);
  } catch (error) {
    cerrarSesion();
    mostrarMensaje(error.message, "error");
  }
});