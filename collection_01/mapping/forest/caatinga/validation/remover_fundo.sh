#!/usr/bin/env bash
# Remove o fundo (branco + painel cinza-claro de cantos arredondados) dos PNGs de mapa.
#
# Usa ImageMagick (magick). O fundo vira transparente por "balde de tinta" a partir das
# bordas da imagem: so some o que esta LIGADO a borda. Os buracos brancos dentro do mapa
# (sem dado) ficam como estao, porque o contorno escuro do bioma separa dentro e fora.
#
# Uso:
#   ./remover_fundo.sh                 # pasta carbono/ -> carbono/sem_fundo/
#   ./remover_fundo.sh PASTA [SAIDA] [FUZZ]
#     FUZZ = tolerancia de cor (padrao 6%): cobre o branco e o painel #f6f8f6.
#            Aumente se sobrar halo claro; diminua se comer borda do mapa.
# Os originais nao sao alterados.

set -euo pipefail

PASTA="${1:-$(dirname "$0")/carbono}"
SAIDA="${2:-$PASTA/sem_fundo}"
FUZZ="${3:-6%}"

command -v magick >/dev/null || { echo "ImageMagick (magick) nao encontrado"; exit 1; }
mkdir -p "$SAIDA"

shopt -s nullglob nocaseglob
arquivos=("$PASTA"/*.png "$PASTA"/*.jpg "$PASTA"/*.jpeg)
[ ${#arquivos[@]} -eq 0 ] && { echo "nenhuma imagem em $PASTA"; exit 1; }

for img in "${arquivos[@]}"; do
    nome=$(basename "${img%.*}")
    # borda de 1 px da cor do fundo garante que o balde percorre a volta toda da imagem,
    # mesmo onde o mapa encosta na margem; depois a borda e cortada (-shave)
    magick "$img" -alpha set -bordercolor '#f6f8f6' -border 1 \
        -fill none -fuzz "$FUZZ" -draw "color 0,0 floodfill" \
        -shave 1x1 -trim +repage \
        "$SAIDA/${nome}.png"
    echo "ok  $SAIDA/${nome}.png"
done
