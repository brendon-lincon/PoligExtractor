import ezdxf
import re
import pathlib
import math

from ezdxf.math import Vec3

# Obtiene el directorio del script en ejecución
directorio_script = pathlib.Path(__file__).parent.absolute()
print(f"El directorio del script actual es: {directorio_script}")

def calc_area(vertices):
    """
    Calcula el área de un polígono a partir de las coordenadas de sus vértices.
    
    Parámetros:
        vertices: lista de tuplas [(x0, y0), (x1, y1), ..., (xn, yn)]
                  Los vértices deben estar en orden (horario o antihorario).
    
    Retorna:
        area (float) -> área positiva del polígono
    """
    if vertices[0] != vertices[-1]:
        vertices = vertices + [vertices[0]]  # cerrar polígono

    n = len(vertices) - 1
    area = 0
    for i in range(n):
        xi, yi = vertices[i]
        x_next, y_next = vertices[i+1]
        area += xi * y_next - x_next * yi

    return abs(area) / 2.0


def calcular_centroide_poligono(vertices):
    """
    Calcula o centroide de um polígono 2D dadas as coordenadas de seus vértices.

    Args:
        vertices (list): Uma lista de tuplas ou objetos Vec3 representando os vértices do polígono.
                         Ex: [(x1, y1), (x2, y2), ...]

    Returns:
        tuple: Uma tupla (Cx, Cy) representando as coordenadas do centroide,
               ou None se o polígono tiver menos de 3 vértices.
    """
    if len(vertices) < 3:
        return None

    # Garante que os vértices sejam objetos Vec3 para facilitar o acesso às coordenadas
    pontos = [Vec3(v) for v in vertices]
    
    # Se o polígono não estiver fechado, adicione o primeiro ponto ao final
    if not pontos[0].isclose(pontos[-1]):
        pontos.append(pontos[0])

    area_sinal = 0.0
    centroide_x = 0.0
    centroide_y = 0.0

    for i in range(len(pontos) - 1):
        xi, yi = pontos[i].x, pontos[i].y
        xi1, yi1 = pontos[i+1].x, pontos[i+1].y

        fator = (xi * yi1) - (xi1 * yi)
        area_sinal += fator
        centroide_x += (xi + xi1) * fator
        centroide_y += (yi + yi1) * fator

    if area_sinal == 0:
        # A área é zero, o que pode acontecer para polígonos degenerados.
        # Nesses casos, o centroide pode ser considerado a média aritmética dos vértices.
        soma_x = sum(p.x for p in pontos[:-1])
        soma_y = sum(p.y for p in pontos[:-1])
        num_vertices = len(pontos) - 1
        return (soma_x / num_vertices, soma_y / num_vertices)

    area_final = area_sinal / 2.0
    fator_centroide = 1.0 / (6.0 * area_final)

    Cx = fator_centroide * centroide_x
    Cy = fator_centroide * centroide_y

    return (Cx, Cy)


def calc_angle(vertices):
    """
    Calcula la orientación aproximada de un polígono.
    Retorna el ángulo en grados respecto al eje X.
    """
    # Centroid
    cx, cy = calcular_centroide_poligono(vertices)
    
    # Trasladar polígono al origen
    pts = [(x-cx, y-cy) for x, y in vertices]

    # Covarianza
    n = len(pts)
    sum_xx = sum(x*x for x, y in pts)
    sum_xy = sum(x*y for x, y in pts)
    sum_yy = sum(y*y for x, y in pts)

    # Ángulo principal = 0.5 * arctan(2*sum_xy / (sum_xx - sum_yy))
    angle_rad = 0.5 * math.atan2(2*sum_xy, sum_xx - sum_yy)
    angle_deg = math.degrees(angle_rad)
    return angle_deg




def parse_coordinate(coord_str):
    """
    Analisa uma string de coordenada (E ou N) e retorna um float.
    Lida com vários formatos de separadores decimais/de milhares.
    """
    if not isinstance(coord_str, str):
        return None

    # 1. Remove 'm' e espaços em branco
    cleaned_str = coord_str.replace('m', '').strip()

    # 2. Tratamento específico para o possível erro de prefixo '1' em "1594.039,731" (Matrícula 114114, P6) [1]
    # Esta é uma heurística baseada nos dados fornecidos.
    if cleaned_str.startswith('1') and len(cleaned_str) > 1:
        temp_str_after_1 = cleaned_str[1:]
        # Verifica se a string após remover o '1' parece ser uma coordenada válida
        if (',' in temp_str_after_1 or '.' in temp_str_after_1) and \
           re.match(r'^\d+(\.?\d+)*,?\d+$', temp_str_after_1.replace('.', '')): # Verifica um formato numérico flexível
            cleaned_str = temp_str_after_1

    # 3. Determina o separador decimal real (o mais à direita)
    last_comma_idx = cleaned_str.rfind(',')
    last_dot_idx = cleaned_str.rfind('.')

    num_str_for_float = ""

    if last_comma_idx > last_dot_idx: # Vírgula é o último separador (estilo europeu/brasileiro: 1.234,56)
        # Remove todos os pontos (separadores de milhar)
        processed_str = cleaned_str.replace('.', '')
        # Substitui a vírgula decimal por ponto
        num_str_for_float = processed_str.replace(',', '.')
    elif last_dot_idx > last_comma_idx: # Ponto é o último separador (estilo americano: 1,234.56)
        # Remove todas as vírgulas (separadores de milhar)
        processed_str = cleaned_str.replace(',', '')
        # O ponto já é o separador decimal
        num_str_for_float = processed_str
    elif last_comma_idx != -1: # Apenas vírgulas, uma ou múltiplas. Assume que a última é decimal.
        parts = cleaned_str.split(',')
        num_str_for_float = ''.join(parts[:-1]) + '.' + parts[-1] if len(parts) > 1 else cleaned_str.replace(',', '.')
    elif last_dot_idx != -1: # Apenas pontos, um ou múltiplos. Assume que o último é decimal.
        parts = cleaned_str.split('.')
        num_str_for_float = ''.join(parts[:-1]) + '.' + parts[-1] if len(parts) > 1 else cleaned_str
    else: # Sem separadores (número inteiro)
        num_str_for_float = cleaned_str
    
    # 4. Limpeza final para garantir que restem apenas dígitos e um ponto (decimal)
    num_str_for_float = re.sub(r'[^\d.]', '', num_str_for_float)
    if num_str_for_float.count('.') > 1: # Se, por algum motivo, restarem múltiplos pontos, mantém apenas o último como decimal
        parts = num_str_for_float.split('.')
        num_str_for_float = ''.join(parts[:-1]) + '.' + parts[-1]

    try:
        return float(num_str_for_float)
    except ValueError:
        print(f"Aviso: Não foi possível analisar a coordenada '{coord_str}'. Limpo para: '{num_str_for_float}'. Por favor, verifique a fonte original para possíveis erros de digitação ou formatos inesperados.")
        return None

def read_coordinates_from_file(filepath):
    """
    Lê as coordenadas de um determinado arquivo de texto.
    Assume que o arquivo é gerado a partir do formato de tabela fornecido anteriormente.
    """
    coordinates = []
    try:
        with open(str(directorio_script)+'/'+filepath, 'r', encoding='utf-8') as f:
            data_started = False
            for line in f:
                if "Vértice" in line and "Coordenada E" in line and "Coordenada N" in line: # Linha do cabeçalho
                    data_started = True
                    continue
                if data_started and "---" in line: # Linha separadora
                    continue
                if data_started and not line.strip(): # Pula linhas vazias após o cabeçalho
                    continue
                
                # Expressão regular para extrair as coordenadas E e N do formato da tabela
                # Exemplo: "| P1 | 593.948,930 m | 9.717.567,876 m |   |"
                match = re.match(r'\|\s*P\d+\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|', line)
                if match:
                    e_coord_str = match.group(1).strip()
                    n_coord_str = match.group(2).strip()

                    e_val = parse_coordinate(e_coord_str)
                    n_val = parse_coordinate(n_coord_str)

                    if e_val is not None and n_val is not None:
                        coordinates.append((e_val, n_val))
    except FileNotFoundError:
        print(f"Erro: O arquivo '{filepath}' não foi encontrado.")
    except Exception as e:
        print(f"Erro inesperado ao ler o arquivo '{filepath}': {e}")
    return coordinates

def generate_dxf_from_coordinates(all_mat, all_polygons_coords, output_filename=str(directorio_script)+'/'+"poligonos_imoveis.dxf"):
    """
    Gera um arquivo DXF com múltiplos polígonos.
    """
    doc = ezdxf.new("R2010")  # Formato DXF R2010
    doc.styles.add("MyFont", font="Arial")

    msp = doc.modelspace()

    for poly_coords in all_polygons_coords:
        if poly_coords:


            # LWPolyline é preferível para polígonos 2D no DXF
            # 'close=True' garante que o polígono seja fechado
            msp.add_lwpolyline(poly_coords, dxfattribs={"color": 7}, close=True) # cor branca, por exemplo


            # Obter os dados do polígono atual
            mat_num = all_mat[all_polygons_coords.index(poly_coords)]
            poly_area = calc_area(poly_coords)
    
            # Criar a string de texto com códigos de formatação para centralização
            # {\qc} -> Inicia o alinhamento centralizado
            # \P -> Código MTEXT para nova linha (mais robusto que \n)
            text_string = f"{{\\qc}}Matrícula n.° {mat_num}\\PA = {poly_area:.2f}m²"

            msp.add_mtext(
                text_string,
                dxfattribs={
                    "char_height": 1.0,
                    "width": max(len(f"Matrícula n.° {mat_num}"), len(f"A = {poly_area:.2f}m²")) + 2, # Largura um pouco maior que a linha mais longa
                    "rotation": calc_angle(poly_coords),
                    "insert": calcular_centroide_poligono(poly_coords),
                    "attachment_point": 5,    # 5 = Meio Centro
                    "style": "MyFont",
                    }
                    )
            """
            msp.add_mtext("Matrícula n.° "+all_mat[all_polygons_coords.index(poly_coords)]+"\n"+"A = "+f"{calc_area(poly_coords):.2f}"+"m²", dxfattribs={
                "char_height": 1.0,       # Altura
                "width": max(len(all_mat[all_polygons_coords.index(poly_coords)]) + len(f"{calc_area(poly_coords):.2f}"), 20),   # Ancho de la caja
                "rotation": calc_angle(poly_coords),
                "insert": calcular_centroide_poligono(poly_coords),      # Punto de inserción (X, Y)
                "attachment_point": 5,    # 5 = centro medio
                "style": "MyFont",       # Estilo de texto})
                }
            )
            """

        else:
            print("Aviso: Pulando um conjunto vazio de coordenadas.")

    try:
        doc.saveas(output_filename)
        print(f"Arquivo DXF '{output_filename}' gerado com sucesso.")
    except Exception as e:
        print(f"Erro ao salvar o arquivo DXF: {e}")

# Parte principal do script
if __name__ == "__main__":
    # Lista dos números de matrícula que possuem dados de coordenadas geográficas
    matriculas_com_coordenadas = [
        "114114", "114115", "114116", "114117",
        "114118", "114119", "114120", "114121"
    ]

    all_polygons_data = []

    print("Iniciando leitura dos arquivos de coordenadas...")
    for matricula in matriculas_com_coordenadas:
        filename = f"matricula_{matricula}.txt"
        print(f"Lendo {filename}...")
        coords = read_coordinates_from_file(filename)
        if coords:
            all_polygons_data.append(coords)
            print(f"  {len(coords)} vértices lidos para a matrícula {matricula}.")
        else:
            print(f"  Nenhuma coordenada encontrada ou erro na leitura para a matrícula {matricula}. Este imóvel não será incluído no DXF.")

    if not all_polygons_data:
        print("Nenhum dado de polígono válido foi lido. O arquivo DXF não será gerado.")
    else:
        print("Gerando arquivo DXF...")
        generate_dxf_from_coordinates(matriculas_com_coordenadas, all_polygons_data, str(directorio_script)+'/'+"poligonos_imoveis.dxf")
        print("Processo concluído.")