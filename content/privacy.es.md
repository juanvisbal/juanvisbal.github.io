---
title: Privacidad
layout: about
outputs: [HTML, markdown]
note: "Cómo trata este sitio tus datos."
description: "Prácticas de privacidad de juanvisbal.com: preferencias locales, corazones, comentarios, alojamiento y tus opciones."
llms: Cómo trata este sitio las preferencias, los corazones, los comentarios y los datos de alojamiento.
stylesheet: about.css
lastmod: 2026-12-02
---
Este es un sitio personal y blog estático creado con Hugo y alojado en Cloudflare Pages. No tiene cuentas, publicidad, analítica ni cookies de seguimiento. Esta política explica los datos limitados que utiliza el sitio.

## Preferencias guardadas en tu navegador

El control de tema guarda tu elección clara u oscura en `localStorage` con la clave `color-scheme`. Al elegir Sistema se elimina esa preferencia. El control de corazones guarda un identificador aleatorio de visitante y las publicaciones que te gustaron en `localStorage`. Estos valores permanecen en tu navegador y no son cookies. Puedes borrarlos desde la configuración del navegador.

## Corazones

Cuando marcas que te gusta una publicación, el servicio Open Heart guarda el total agregado, un hash SHA-256 de tu identificador aleatorio y un hash SHA-256 de tu dirección IP combinada con la ruta de la publicación y el día actual. No se guardan la dirección IP ni el identificador aleatorio en su forma original. Los hashes diarios derivados de la IP se eliminan después de dos días. El hash del identificador de visitante se conserva mientras existe tu corazón para poder retirarlo cuando lo quites. El servicio funciona con Cloudflare Pages Functions y D1.

## Comentarios y servicios externos

Al cargar comentarios, tu navegador contacta la API pública de Bluesky y la API de Mastodon de social.lol. Esos servicios reciben datos técnicos como tu dirección IP y la publicación o cuenta solicitada. Se aplican sus propias políticas de privacidad. El texto de los comentarios y las fotos de perfil son información pública proporcionada por esos servicios. Los enlaces a GitHub, LinkedIn, Bluesky, Mastodon, Letterboxd y otros sitios te llevan a servicios independientes con sus propias prácticas.

## Alojamiento y registros de seguridad

Cloudflare sirve el sitio y procesa datos técnicos como la dirección IP, el agente de usuario del navegador, la URL solicitada y la hora para entregar, proteger y mantener el servicio. Cloudflare determina la conservación de sus registros y el procesamiento internacional según su propia política de privacidad. Este sitio no vende datos de visitantes ni los comparte con proveedores de publicidad o analítica.

## Correo y publicaciones públicas

Si me escribes, recibo tu dirección y la información que decidas enviar, y la conservo solo el tiempo necesario para responder y mantener la conversación resultante. Las publicaciones, respuestas, corazones y copias en redes sociales son públicos. La publicación cruzada envía las nuevas entradas y sus imágenes públicas a Bluesky, Mastodon y /dev/null.

## Base legal y tus derechos

El procesamiento técnico limitado responde al interés legítimo de entregar y proteger el sitio y ofrecer las funciones que solicitas. El almacenamiento del tema se realiza tras una acción explícita tuya. Según tu lugar de residencia, puedes tener derechos de acceso, corrección, eliminación, restricción, objeción o portabilidad de datos, y de presentar una reclamación ante una autoridad de protección de datos. Puedes gestionar las preferencias locales y los corazones desde el navegador o los controles de la página. Para datos de alojamiento, contacta con Cloudflare. Para cualquier dato bajo mi control o preguntas de privacidad, escribe a [me@juanvisbal.com](mailto:me@juanvisbal.com).

Última actualización: 2 de diciembre de 2026.
