# Bot de trading: tu web actualizada cada mañana

## Instalación en 3 pasos (unos 5 minutos)

1. **Crea el repositorio:** abre https://github.com/new?name=trading-bot&visibility=public, deja todo como está y pulsa **Create repository**.
   Si no tienes cuenta de GitHub, créala antes; es gratis.
2. **Activa la web:** en el repositorio ve a **Settings → Pages** y, en *Source*, elige **GitHub Actions**.
3. **Sube los archivos:** vuelve a la pestaña **Code**, pulsa **uploading an existing file**, arrastra **todo el contenido de esta carpeta** y pulsa **Commit changes**.

Y ya está. En 2 o 3 minutos tu web estará en **https://TU-USUARIO.github.io/trading-bot/**.
En el iPhone, ábrela en Safari y pulsa **Compartir → Añadir a pantalla de inicio**.

A partir de ahí se actualiza sola de lunes a viernes por la mañana.
Para cambiar los valores que vigilas, edita `config.yaml` en GitHub con el icono del lápiz y la web se regenera sola.

> El repositorio es público porque las webs gratuitas de GitHub lo exigen. Se verán tus valores vigilados y sus análisis.
> Tu cartera nunca se sube: se guarda solo en tu navegador.

## Opcional: aviso diario por Telegram
1. En Telegram, abre **@BotFather**, envía `/newbot` y sigue los pasos. Copia el **token** que te da.
2. Escríbele "hola" a tu bot nuevo.
3. En GitHub ve a **Settings → Secrets and variables → Actions → New repository secret**. Pon de nombre `TELEGRAM_TOKEN` y como valor el token.

Desde la siguiente ejecución recibirás el resumen cada mañana. Para probarlo ya: **Actions → Bot diario de mercado → Run workflow**.

## Si algo falla
En la pestaña **Actions**, la ejecución con ❌ muestra el error. Cópialo y pégaselo a Claude.

## Aviso
Herramienta de apoyo, no asesoramiento financiero. El bot no compra ni vende: decides tú.
