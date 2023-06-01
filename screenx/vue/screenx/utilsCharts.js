export function errorBarsRender (params, api) {
    const xValue = api.value(0);
    const yValue = api.value(1);
    const err = api.value(2);
    const highPoint = api.coord([xValue, yValue + err]);
    const lowPoint = api.coord([xValue, yValue - err]);
    // const halfWidth = api.size([1, 0])[0] * 0.1;
    const halfWidth = 3;
    const style = {
        stroke: api.visual('color'),
        fill: undefined
    };
    return {
        type: 'group',
        children: [
            {
                type: 'line',
                // transition: ['shape'],
                shape: {
                    x1: highPoint[0] - halfWidth,
                    y1: highPoint[1],
                    x2: highPoint[0] + halfWidth,
                    y2: highPoint[1]
                },
                style
            },
            {
                type: 'line',
                // transition: ['shape'],
                shape: {
                    x1: highPoint[0],
                    y1: highPoint[1],
                    x2: lowPoint[0],
                    y2: lowPoint[1]
                },
                style
            },
          {
            type: 'line',
            // transition: ['shape'],
            shape: {
                x1: lowPoint[0] - halfWidth,
                y1: lowPoint[1],
                x2: lowPoint[0] + halfWidth,
                y2: lowPoint[1]
            },
            style,
          }
        ]
      };
}