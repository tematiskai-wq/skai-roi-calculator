<?php
/**
 * Plugin Name: SKAI — калькуляторы автопарка
 * Description: Добавляет шорткод [skai_calculator] для оценки потерь от ДТП и окупаемости видеоаналитики.
 * Version: 1.1.1
 * Requires PHP: 7.4
 * Author: SKAI
 */

defined( 'ABSPATH' ) || exit;

add_shortcode( 'skai_calculator', static function ( $atts ) {
    $atts = shortcode_atts(
        array( 'mode' => 'both', 'start' => 'losses' ),
        $atts,
        'skai_calculator'
    );
    $mode = in_array( $atts['mode'], array( 'losses', 'payback' ), true ) ? $atts['mode'] : 'both';
    $start = 'payback' === $atts['start'] ? 'payback' : 'losses';
    wp_enqueue_script(
        'skai-calculators',
        plugins_url( 'web/skai-calculator.js', __FILE__ ),
        array(),
        '1.1.1',
        true
    );

    return sprintf(
        '<skai-calculator mode="%s" start="%s"></skai-calculator>',
        esc_attr( $mode ),
        esc_attr( $start )
    );
} );
