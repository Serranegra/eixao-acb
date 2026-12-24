<p align="center">
  <img src="docs/eixao_icone.png" width="140" alt="Placa de velocidade: 80 riscado, 60">
</p>

<h1 align="center">Eixão a 60 km/h: vale a pena?</h1>
<p align="center"><i>Uma análise de custo-benefício da redução de velocidade no Eixão (DF-002).</i></p>
# Reduzir a velocidade no Eixão vale a pena? Uma análise de custo-benefício

Código da análise de custo-benefício (ACB) da redução do limite de velocidade no **Eixão (DF-002, Brasília), de 80 para 60 km/h**.

> **Status:** análise preliminar. O artigo completo está em preparação para submissão a periódico. Este repositório traz só o código; o artigo será disponibilizado depois.

---

## A pergunta

Reduzir a velocidade de uma via tem um efeito bom e outro ruim, e os dois são bem conhecidos. Do lado bom, há menos mortes e menos feridos, porque batidas a velocidades menores são muito menos graves. Do lado ruim, todo mundo que passa pela via leva mais tempo para chegar aonde vai. Numa via de tráfego intenso como o Eixão, isso significa muita gente perdendo um pouco de tempo todos os dias.

Uma ACB coloca os dois lados na mesma unidade, reais, e pergunta qual pesa mais. Para isso, ela precisa de um preço para a vida. Escolher esse valor é sempre contestável, e o resultado costuma depender muito dele.

Por isso esta análise inverte a pergunta. Em vez de assumir um valor para a vida e calcular se a medida compensa, ela calcula **quanto uma vida precisaria valer para que a medida se pagasse**. Esse é o **VEV\***, o valor estatístico da vida de equilíbrio. O VEV\* é então comparado com o VEV que o próprio GDF usa oficialmente. Se o VEV\* fica abaixo do oficial, a medida passa no teste pelos critérios do próprio governo. Se fica acima, ela só se justifica se a vida valer mais do que o governo reconhece nas suas outras decisões.

---

## Principais resultados

Medianas de 100.000 simulações, em R$ de out/2026:

| Indicador                                      | Valor                 |
| ---------------------------------------------- | --------------------- |
| Óbitos evitados (ΔM)                         | 2,03 por ano          |
| Feridos evitados (ΔS)                         | 20,61 por ano         |
| Custo do tempo adicional (ΔC_tempo)           | R$ 41,77 mi por ano   |
| Benefício anual                               | R$ 16,28 mi por ano   |
| VPL (20 anos, TSD 8,5%)                        | −R$ 240,69 mi        |
| Razão benefício-custo (RBC)                  | 0,39                  |
| **VEV\*** (valor da vida de equilíbrio) | **R$ 19,67 mi** |
| VEV oficial do GDF, atualizado                 | ≈ R$ 7,11 mi         |
| Probabilidade de a medida ser viável          | 0%                    |

Na prática, a medida só se paga se cada vida valer **cerca de 2,8 vezes** o valor que o GDF usa como referência. Em nenhuma das 100.000 simulações o VEV\* ficou abaixo do valor oficial.

O motivo é a escala. A redução evita cerca de 2 mortes por ano, mas o custo de tempo se espalha por todos os usuários da via. Somados, eles passam cerca de 784 mil passageiros-hora a mais no trânsito por ano, o equivalente a **89 anos de vida por ano**. Cada pessoa perde muito pouco tempo, mas o total é grande.

O resultado também é difícil de inverter. Ele só muda se a mortalidade de base for quase o triplo da estimada (13,9 óbitos/ano, +172%) ou se o valor do tempo for 61% menor do que o usado.

---

## Como a análise funciona

### 1. Quanto a velocidade afeta a segurança

A relação entre velocidade e acidentes não é linear: um pequeno aumento de velocidade aumenta muito a energia de uma batida e, portanto, sua gravidade. A análise usa o **Modelo de Potência de Nilsson**, a referência mais usada na literatura para isso:

$$
\frac{Y_2}{Y_1} = \left(\frac{v_2}{v_1}\right)^{\gamma}
$$

$Y$ é o número de vítimas, $v$ é a velocidade média antes e depois e $\gamma$ é a elasticidade. Ela é maior para óbitos ($\gamma_M \approx 3{,}8$) do que para feridos ($\gamma_S \approx 2{,}2$), porque a gravidade cresce mais rápido que a frequência. Isso quer dizer que reduzir a velocidade média em 10% reduz as mortes em cerca de 33%.

Um detalhe importante: o que entra no modelo é a **velocidade praticada**, não o limite. Reduzir a placa de 80 para 60 km/h não faz todo mundo andar a 60. Por isso as velocidades antes e depois são parâmetros próprios, com sua própria incerteza.

### 2. Quantas pessoas morrem hoje

A base é o número de mortes no Eixão: 36 óbitos em 7 anos com dados disponíveis (DETRAN, 2017–19, e PCDF, 2022–25), cerca de 5 por ano. Como são poucos eventos, a incerteza é grande. Em vez de usar só a média, o modelo usa o intervalo de confiança exato de Poisson, de 3,6 a 7,1 óbitos por ano.

### 3. Quanto custa o tempo perdido

O custo do tempo multiplica quantas pessoas passam pela via, a distância que elas percorrem, quanto tempo a mais cada uma leva com a velocidade menor e quanto vale uma hora delas (o valor do tempo, VOT):

$$
\Delta C_{\text{tempo}} = \text{passageiros} \times \text{distância} \times \left(\frac{1}{v_2} - \frac{1}{v_1}\right) \times \text{VOT}
$$

### 4. O valor da vida de equilíbrio

Com isso, o VEV\* é o valor que zera a conta. O custo do tempo, descontado do que se economiza com feridos, é dividido pelas mortes evitadas:

$$
\text{VEV}^* = \frac{\Delta C_{\text{tempo}} - \Delta S \cdot C_S}{\Delta M}
$$

Todo o benefício pela redução de mortes fica dentro do VEV\*. Os efeitos sobre combustível e emissões não entram no cálculo principal; o Apêndice B do artigo calcula um limite superior para eles e mostra que não mudam a conclusão.

### 5. Como a incerteza é tratada

Quase nenhum parâmetro é conhecido com precisão: volume de tráfego, velocidades, elasticidades, ocupação dos veículos, custos. Em vez de escolher um valor para cada um, cada parâmetro recebe uma **distribuição Beta-PERT**, definida por um mínimo, um valor mais provável e um máximo, tirados de dados oficiais e da literatura.

O modelo então sorteia 100.000 combinações de parâmetros e calcula o resultado para cada uma (**simulação de Monte Carlo**). Em vez de um único número, o resultado é uma distribuição, e dá para perguntar, por exemplo, em quantos dos cenários sorteados a medida seria viável.

Alguns parâmetros não são independentes. Se os motoristas andam mais rápido hoje, provavelmente também vão andar mais rápido depois da redução. Essa ligação entre as velocidades antes e depois ($\rho = 0{,}7$) é imposta por uma **cópula gaussiana**, que correlaciona os sorteios sem alterar a distribuição de cada parâmetro.

Valores monetários de anos diferentes são atualizados pelo IPCA até out/2026. Benefícios e custos futuros são trazidos a valor presente com a taxa social de desconto de 8,5% ao ano, ao longo de 20 anos.

### 6. Robustez

Os testes servem para checar se a conclusão depende de alguma escolha específica:

- **Cenários alternativos:** mudam hipóteses que favorecem a medida. No cenário A, todas as mortes são atribuídas à velocidade. No B, o custo por ferido é contado por inteiro. No C, o valor do tempo inclui todas as faixas de renda.
- **Sensibilidade:** mede quais parâmetros mais pesam no VEV\* (correlação de Spearman e PRCC). Isso mostra onde a incerteza importa.
- **Dependência entre parâmetros:** refaz a simulação com outras hipóteses de correlação, inclusive extremas, para ver se a cópula muda o resultado (Tabelas 5 e 6 do artigo).
- **Valores de equilíbrio:** calcula quanto cada parâmetro teria de mudar, sozinho, para a medida passar a ser viável (Tabela 7).

---

## Como rodar

Requer Python 3.10 ou superior.

```bash
git clone https://github.com/Serranegra/eixao-acb.git
cd eixao-acb
pip install -r requirements.txt
python run_all.py
```

O código tenta baixar o IPCA direto da API do Banco Central. Para rodar sem internet ou garantir reprodutibilidade exata, salve a série em `data/ipca_sgs433.csv` e use:

```bash
python run_all.py --offline
```

**Formato do CSV:** sem cabeçalho, separador `;`, data `dd/mm/aaaa` e variação mensal em %, de dez/2014 em diante:

```
01/12/2014;0.78
01/01/2015;1.24
...
```

Download: [https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=csv&amp;dataInicial=01/12/2014](https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=csv&dataInicial=01/12/2014)

Para usar outro arquivo: `python run_all.py --ipca-csv caminho/do/arquivo.csv`.

A semente aleatória é fixa, então rodar de novo com o mesmo IPCA gera exatamente os mesmos números. A execução completa leva menos de um minuto em um computador comum.

---

## Estrutura

```
eixao-acb/
├── run_all.py          roda a análise inteira
├── src/
│   ├── config.py       parâmetros, distribuições e caminhos
│   ├── ipca.py         fatores de atualização pelo IPCA
│   ├── sampling.py     Beta-PERT e cópula gaussiana
│   ├── model.py        simulação (cenário base e cenários A, B, C)
│   ├── tables.py       tabelas em CSV e LaTeX
│   ├── sensitivity.py  sensibilidade global e valores de equilíbrio
│   ├── plots.py        figuras
│   ├── robustness.py   robustez às hipóteses de correlação
│   └── appendix_b.py   Apêndice B e números citados no texto
├── data/               série do IPCA (adicionada pelo usuário)
└── results/            tudo o que o código gera
```

Todos os parâmetros do modelo e suas faixas de incerteza ficam em `src/config.py`. Se você discorda de alguma hipótese, basta alterar o valor ali e rodar de novo para ver se a conclusão muda.

### O que é gerado em `results/`

| Pasta                    | Conteúdo                                                                                                                                          |
| ------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tables/`              | resumo do cenário base, cenários, sensibilidade e valores de equilíbrio (CSV)                                                                   |
| `latex/`               | as mesmas tabelas em LaTeX, no padrão ABNT                                                                                                        |
| `figures/`             | figuras 00 a 08: balança de custos e benefícios, distribuição do VEV\*, cenários, tornado de sensibilidade, fronteira de viabilidade e outras |
| `robustez_correlacao/` | testes de dependência entre parâmetros (CSV, LaTeX e figura 09)                                                                                  |
| `json/`                | números citados no texto e valores de equilíbrio                                                                                                 |

---

## Como citar

> BARBOSA, Henrique. *Análise de custo-benefício da redução de velocidade no Eixão (DF-002)*. 2026. Código disponível em: [https://github.com/Serranegra</eixao-acb>.](<https://github.com/%3CSerranegra>)

## [Licença](<https://github.com/%3CSerranegra>)

[Código sob licença ](<https://github.com/%3CSerranegra>)[MIT](LICENSE).

## Contato

Henrique Barbosa, graduando em Ciências Econômicas na Universidade de Brasília (UnB).
Dúvidas, críticas e sugestões são bem-vindas: abra uma *issue* ou escreva para hserranegra@gmail.com.
