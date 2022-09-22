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


export function FillBetweenRenderer(lines){
    /*
        Creates area between two lines defined by coordinates

        @lines: Array[2]: 2 items Array with coorinates for both curves:
        [
            [ // 1st line
                [x00, y00], [x01, y01], ...
            ],

            [ // 2nd line
                [x10, y10], [x11, y11], ...
            ]
        ]
    */
    return function(params, api){
        if (params.context.rendered) {
            return;
        }
        params.context.rendered = true;
        const points = [];

        for(const coords of lines[0]){
            points.push(api.coord(coords));
        }

        for(let i=lines[1].length - 1; i>=0; i--){
            points.push(api.coord(lines[1][i]));
        }
        let color = api.visual('color');
        return {
          type: 'polygon',
          transition: ['shape'],
          shape: {
            points: points
          },
          style: {
            fill: color,
            // stroke: echarts.color.lift(color, 0.1)
          },
        };
    }
}