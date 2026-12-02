-- ============================================================
-- TechSolutions · Script de creación de la base de datos MySQL
-- Generado a partir de las migraciones de Django (python manage.py migrate)
-- Motor: InnoDB · Juego de caracteres: utf8mb4
-- ============================================================

CREATE DATABASE IF NOT EXISTS techsolutions CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE techsolutions;

-- Las tablas se crean en orden alfabético; se desactiva la verificación de
-- llaves foráneas durante la creación y se reactiva al final.
SET FOREIGN_KEY_CHECKS = 0;

CREATE TABLE `auth_group` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `auth_group_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `group_id` int(11) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `auth_permission` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int(11) NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `authtoken_token` (
  `key` varchar(40) NOT NULL,
  `created` datetime(6) NOT NULL,
  `user_id` bigint(20) NOT NULL,
  PRIMARY KEY (`key`),
  UNIQUE KEY `user_id` (`user_id`),
  CONSTRAINT `authtoken_token_user_id_35299eff_fk_usuarios_usuario_id` FOREIGN KEY (`user_id`) REFERENCES `usuarios_usuario` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `catalogo_categoria` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(80) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `nombre` (`nombre`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `catalogo_producto` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `codigo` varchar(20) NOT NULL,
  `nombre` varchar(120) NOT NULL,
  `precio_base` decimal(10,2) NOT NULL,
  `stock` int(10) unsigned NOT NULL CHECK (`stock` >= 0),
  `stock_minimo` int(10) unsigned NOT NULL CHECK (`stock_minimo` >= 0),
  `activo` tinyint(1) NOT NULL,
  `categoria_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `codigo` (`codigo`),
  KEY `catalogo_producto_categoria_id_19eecf17_fk_catalogo_categoria_id` (`categoria_id`),
  CONSTRAINT `catalogo_producto_categoria_id_19eecf17_fk_catalogo_categoria_id` FOREIGN KEY (`categoria_id`) REFERENCES `catalogo_categoria` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `django_admin_log` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext DEFAULT NULL,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint(5) unsigned NOT NULL CHECK (`action_flag` >= 0),
  `change_message` longtext NOT NULL,
  `content_type_id` int(11) DEFAULT NULL,
  `user_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_usuarios_usuario_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_usuarios_usuario_id` FOREIGN KEY (`user_id`) REFERENCES `usuarios_usuario` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `django_content_type` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `django_migrations` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `inventario_movimientoinventario` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `tipo` varchar(15) NOT NULL,
  `cantidad` int(10) unsigned NOT NULL CHECK (`cantidad` >= 0),
  `stock_anterior` int(10) unsigned NOT NULL CHECK (`stock_anterior` >= 0),
  `stock_resultante` int(10) unsigned NOT NULL CHECK (`stock_resultante` >= 0),
  `fecha` datetime(6) NOT NULL,
  `producto_id` bigint(20) NOT NULL,
  `usuario_id` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `inventario_movimient_producto_id_cec1a696_fk_catalogo_` (`producto_id`),
  KEY `inventario_movimient_usuario_id_6ba25fdb_fk_usuarios_` (`usuario_id`),
  CONSTRAINT `inventario_movimient_producto_id_cec1a696_fk_catalogo_` FOREIGN KEY (`producto_id`) REFERENCES `catalogo_producto` (`id`),
  CONSTRAINT `inventario_movimient_usuario_id_6ba25fdb_fk_usuarios_` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios_usuario` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `inventario_notificacion` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `mensaje` varchar(200) NOT NULL,
  `leida` tinyint(1) NOT NULL,
  `fecha` datetime(6) NOT NULL,
  `producto_id` bigint(20) NOT NULL,
  `usuario_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `inventario_notificac_producto_id_7a9387b4_fk_catalogo_` (`producto_id`),
  KEY `inventario_notificac_usuario_id_f31669d9_fk_usuarios_` (`usuario_id`),
  CONSTRAINT `inventario_notificac_producto_id_7a9387b4_fk_catalogo_` FOREIGN KEY (`producto_id`) REFERENCES `catalogo_producto` (`id`),
  CONSTRAINT `inventario_notificac_usuario_id_f31669d9_fk_usuarios_` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios_usuario` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `pagos_configuracionpasarela` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `codigo` varchar(20) NOT NULL,
  `nombre` varchar(50) NOT NULL,
  `habilitada` tinyint(1) NOT NULL,
  `actualizado` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `codigo` (`codigo`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `pagos_transaccion` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `pedido_id` varchar(30) NOT NULL,
  `pasarela` varchar(20) NOT NULL,
  `monto` decimal(10,2) NOT NULL,
  `estado` varchar(10) NOT NULL,
  `referencia` varchar(60) NOT NULL,
  `mensaje` varchar(200) NOT NULL,
  `fecha` datetime(6) NOT NULL,
  `usuario_id` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `pagos_transaccion_usuario_id_23633e5c_fk_usuarios_usuario_id` (`usuario_id`),
  CONSTRAINT `pagos_transaccion_usuario_id_23633e5c_fk_usuarios_usuario_id` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios_usuario` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `pedidos_itempedido` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `cantidad` int(10) unsigned NOT NULL CHECK (`cantidad` >= 0),
  `precio_unitario` decimal(10,2) NOT NULL,
  `producto_id` bigint(20) NOT NULL,
  `pedido_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `pedidos_itempedido_producto_id_fdc4ae3b_fk_catalogo_producto_id` (`producto_id`),
  KEY `pedidos_itempedido_pedido_id_27933cba_fk_pedidos_pedido_id` (`pedido_id`),
  CONSTRAINT `pedidos_itempedido_pedido_id_27933cba_fk_pedidos_pedido_id` FOREIGN KEY (`pedido_id`) REFERENCES `pedidos_pedido` (`id`),
  CONSTRAINT `pedidos_itempedido_producto_id_fdc4ae3b_fk_catalogo_producto_id` FOREIGN KEY (`producto_id`) REFERENCES `catalogo_producto` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `pedidos_pedido` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `estado` varchar(10) NOT NULL,
  `descuento_porcentaje` decimal(5,2) NOT NULL,
  `creado` datetime(6) NOT NULL,
  `actualizado` datetime(6) NOT NULL,
  `cliente_id` bigint(20) DEFAULT NULL,
  `creado_por_id` bigint(20) DEFAULT NULL,
  `comprobante` varchar(20) NOT NULL,
  `monto_pagado` decimal(10,2) DEFAULT NULL,
  `pagado_en` datetime(6) DEFAULT NULL,
  `pasarela_pago` varchar(20) NOT NULL,
  `referencia_pago` varchar(60) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `pedidos_pedido_cliente_id_84f4fc73_fk_usuarios_usuario_id` (`cliente_id`),
  KEY `pedidos_pedido_creado_por_id_d4ed62b1_fk_usuarios_usuario_id` (`creado_por_id`),
  CONSTRAINT `pedidos_pedido_cliente_id_84f4fc73_fk_usuarios_usuario_id` FOREIGN KEY (`cliente_id`) REFERENCES `usuarios_usuario` (`id`),
  CONSTRAINT `pedidos_pedido_creado_por_id_d4ed62b1_fk_usuarios_usuario_id` FOREIGN KEY (`creado_por_id`) REFERENCES `usuarios_usuario` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `pedidos_registrocomando` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `comando` varchar(20) NOT NULL,
  `descripcion` varchar(200) NOT NULL,
  `estado_antes` varchar(10) NOT NULL,
  `estado_despues` varchar(10) NOT NULL,
  `memento` json DEFAULT NULL,
  `deshecho` tinyint(1) NOT NULL,
  `fecha` datetime(6) NOT NULL,
  `pedido_id` bigint(20) NOT NULL,
  `usuario_id` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `pedidos_registrocomando_pedido_id_5c449a2e_fk_pedidos_pedido_id` (`pedido_id`),
  KEY `pedidos_registrocoma_usuario_id_8dff20c6_fk_usuarios_` (`usuario_id`),
  CONSTRAINT `pedidos_registrocoma_usuario_id_8dff20c6_fk_usuarios_` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios_usuario` (`id`),
  CONSTRAINT `pedidos_registrocomando_pedido_id_5c449a2e_fk_pedidos_pedido_id` FOREIGN KEY (`pedido_id`) REFERENCES `pedidos_pedido` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `precios_configuracionprecios` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `estrategia` varchar(15) NOT NULL,
  `porcentaje_descuento` decimal(5,2) NOT NULL,
  `recargo_demanda` decimal(5,2) NOT NULL,
  `recargo_temporada` decimal(5,2) NOT NULL,
  `meses_temporada_alta` varchar(40) NOT NULL,
  `actualizado` datetime(6) NOT NULL,
  `actualizado_por_id` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `precios_configuracio_actualizado_por_id_63745597_fk_usuarios_` (`actualizado_por_id`),
  CONSTRAINT `precios_configuracio_actualizado_por_id_63745597_fk_usuarios_` FOREIGN KEY (`actualizado_por_id`) REFERENCES `usuarios_usuario` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `reportes_accesoreporte` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `tipo` varchar(20) NOT NULL,
  `permitido` tinyint(1) NOT NULL,
  `desde_cache` tinyint(1) NOT NULL,
  `fecha` datetime(6) NOT NULL,
  `usuario_id` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `reportes_accesorepor_usuario_id_18993a82_fk_usuarios_` (`usuario_id`),
  CONSTRAINT `reportes_accesorepor_usuario_id_18993a82_fk_usuarios_` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios_usuario` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `usuarios_usuario` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  `rol` varchar(10) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `usuarios_usuario_groups` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `usuario_id` bigint(20) NOT NULL,
  `group_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `usuarios_usuario_groups_usuario_id_group_id_4ed5b09e_uniq` (`usuario_id`,`group_id`),
  KEY `usuarios_usuario_groups_group_id_e77f6dcf_fk_auth_group_id` (`group_id`),
  CONSTRAINT `usuarios_usuario_gro_usuario_id_7a34077f_fk_usuarios_` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios_usuario` (`id`),
  CONSTRAINT `usuarios_usuario_groups_group_id_e77f6dcf_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE `usuarios_usuario_user_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `usuario_id` bigint(20) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `usuarios_usuario_user_pe_usuario_id_permission_id_217cadcd_uniq` (`usuario_id`,`permission_id`),
  KEY `usuarios_usuario_use_permission_id_4e5c0f2f_fk_auth_perm` (`permission_id`),
  CONSTRAINT `usuarios_usuario_use_permission_id_4e5c0f2f_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `usuarios_usuario_use_usuario_id_60aeea80_fk_usuarios_` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios_usuario` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS = 1;
