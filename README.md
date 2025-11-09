# ECS Shooter (Esper + Pygame)

Um jogo 2D simples com arquitetura ECS usando **Esper** e renderização via **Pygame**.


## Requisitos
```bash
pip install -r requirements.txt
# ou
pip install pygame esper
```

## Como executar
```bash
python main.py
```

## o que é ECS (bem na prática)

- Entity (entidade) = um “id” sem comportamento. Pense como “um número” que identifica algo no jogo.

- Components (componentes) = dados puros que descrevem a entidade (posição, cor, raio…). Não têm lógica.

- Systems (sistemas) = funções que rodam a cada frame e varrem as entidades que têm certos componentes, aplicando a lógica (desenhar, mover, colidir…).


## Controles
- **WASD/Setas**: mover
- **Espaço/Z**: atirar
- **R**: reiniciar quando ganhar/perder
- **ESC**: sair

## Entrega
- Inclua um vídeo curto do jogo em execução (suba em um drive e coloque o link no `relatorio.txt`).
- Preencha o `relatorio.txt` com o nome do jogo, conceitos e explicações pedidas.
```

