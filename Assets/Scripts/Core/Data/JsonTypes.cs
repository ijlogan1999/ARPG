using System;
using System.Collections.Generic;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace DrownedStar.Core.Data
{
    /// <summary>A <c>[min, max]</c> pair (schema <c>range2</c>), e.g. a zone level range or a pack member count.</summary>
    [JsonConverter(typeof(Range2Converter))]
    public sealed class Range2
    {
        /// <summary>Lower bound (inclusive).</summary>
        public double Min { get; set; }

        /// <summary>Upper bound (inclusive).</summary>
        public double Max { get; set; }

        /// <summary>Creates an empty range (0, 0).</summary>
        public Range2() { }

        /// <summary>Creates a range.</summary>
        public Range2(double min, double max) { Min = min; Max = max; }

        /// <summary>Lower bound as an integer (for count/level ranges).</summary>
        public int MinInt => (int)Math.Round(Min);

        /// <summary>Upper bound as an integer (for count/level ranges).</summary>
        public int MaxInt => (int)Math.Round(Max);

        /// <inheritdoc/>
        public override string ToString() => "[" + Min + ", " + Max + "]";
    }

    /// <summary>An <c>[x, z]</c> position in metres (schema <c>vec2</c>; x east, z north).</summary>
    [JsonConverter(typeof(Vec2Converter))]
    public sealed class Vec2
    {
        /// <summary>East coordinate in metres.</summary>
        public double X { get; set; }

        /// <summary>North coordinate in metres.</summary>
        public double Z { get; set; }

        /// <summary>Creates (0, 0).</summary>
        public Vec2() { }

        /// <summary>Creates a position.</summary>
        public Vec2(double x, double z) { X = x; Z = z; }

        /// <inheritdoc/>
        public override string ToString() => "(" + X + ", " + Z + ")";
    }

    /// <summary>A <c>[col, row]</c> map cell (schema <c>cell</c>; row 0 is the north edge).</summary>
    [JsonConverter(typeof(CellConverter))]
    public sealed class Cell
    {
        /// <summary>Column, 0 = west edge.</summary>
        public int Col { get; set; }

        /// <summary>Row, 0 = north edge.</summary>
        public int Row { get; set; }

        /// <summary>Creates (0, 0).</summary>
        public Cell() { }

        /// <summary>Creates a cell.</summary>
        public Cell(int col, int row) { Col = col; Row = row; }

        /// <inheritdoc/>
        public override string ToString() => "[" + Col + ", " + Row + "]";
    }

    /// <summary>
    /// A value the schema allows as a single number or an array of numbers (e.g. an enemy attack's
    /// <c>windup_s</c> per combo hit). A single number reads as a one-element list.
    /// </summary>
    [JsonConverter(typeof(NumberListConverter))]
    public sealed class NumberList
    {
        private readonly List<double> _values;

        /// <summary>Creates the list.</summary>
        public NumberList(IEnumerable<double> values) { _values = new List<double>(values); }

        /// <summary>All values in order.</summary>
        public IReadOnlyList<double> Values => _values;

        /// <summary>True when the JSON held an array rather than a single number.</summary>
        public bool WasArray { get; internal set; }

        /// <summary>The first value (the only value when the JSON held a single number).</summary>
        public double First => _values.Count > 0 ? _values[0] : 0.0;

        /// <summary>Number of values.</summary>
        public int Count => _values.Count;
    }

    /// <summary>A value the schema allows as a number or a descriptive string (e.g. <c>aggro_radius_m: "always aware"</c>).</summary>
    [JsonConverter(typeof(NumberOrTextConverter))]
    public sealed class NumberOrText
    {
        /// <summary>The number, or null when the JSON held text.</summary>
        public double? Number { get; set; }

        /// <summary>The text, or null when the JSON held a number.</summary>
        public string Text { get; set; }
    }

    /// <summary>A value the schema allows as a structured object or a free-text description.</summary>
    /// <typeparam name="T">The structured model type.</typeparam>
    [JsonConverter(typeof(ObjectOrTextConverter))]
    public sealed class ObjectOrText<T> where T : class
    {
        /// <summary>The structured value, or null when the JSON held text.</summary>
        public T Value { get; set; }

        /// <summary>The text, or null when the JSON held an object.</summary>
        public string Text { get; set; }
    }

    internal sealed class Range2Converter : JsonConverter<Range2>
    {
        public override Range2 ReadJson(JsonReader reader, Type objectType, Range2 existingValue, bool hasExistingValue, JsonSerializer serializer)
        {
            if (reader.TokenType == JsonToken.Null) return null;
            double[] a = JsonPairs.ReadPair(reader, "range2 [min, max]");
            return new Range2(a[0], a[1]);
        }

        public override void WriteJson(JsonWriter writer, Range2 value, JsonSerializer serializer)
        {
            writer.WriteStartArray(); writer.WriteValue(value.Min); writer.WriteValue(value.Max); writer.WriteEndArray();
        }
    }

    internal sealed class Vec2Converter : JsonConverter<Vec2>
    {
        public override Vec2 ReadJson(JsonReader reader, Type objectType, Vec2 existingValue, bool hasExistingValue, JsonSerializer serializer)
        {
            if (reader.TokenType == JsonToken.Null) return null;
            double[] a = JsonPairs.ReadPair(reader, "vec2 [x, z]");
            return new Vec2(a[0], a[1]);
        }

        public override void WriteJson(JsonWriter writer, Vec2 value, JsonSerializer serializer)
        {
            writer.WriteStartArray(); writer.WriteValue(value.X); writer.WriteValue(value.Z); writer.WriteEndArray();
        }
    }

    internal sealed class CellConverter : JsonConverter<Cell>
    {
        public override Cell ReadJson(JsonReader reader, Type objectType, Cell existingValue, bool hasExistingValue, JsonSerializer serializer)
        {
            if (reader.TokenType == JsonToken.Null) return null;
            double[] a = JsonPairs.ReadPair(reader, "cell [col, row]");
            if (a[0] != Math.Floor(a[0]) || a[1] != Math.Floor(a[1]))
                throw new JsonSerializationException("cell [col, row] must hold integers, got [" + a[0] + ", " + a[1] + "]");
            return new Cell((int)a[0], (int)a[1]);
        }

        public override void WriteJson(JsonWriter writer, Cell value, JsonSerializer serializer)
        {
            writer.WriteStartArray(); writer.WriteValue(value.Col); writer.WriteValue(value.Row); writer.WriteEndArray();
        }
    }

    internal sealed class NumberListConverter : JsonConverter<NumberList>
    {
        public override NumberList ReadJson(JsonReader reader, Type objectType, NumberList existingValue, bool hasExistingValue, JsonSerializer serializer)
        {
            JToken t = JToken.Load(reader);
            if (t.Type == JTokenType.Null) return null;
            if (t.Type == JTokenType.Integer || t.Type == JTokenType.Float)
                return new NumberList(new[] { t.Value<double>() }) { WasArray = false };
            if (t.Type == JTokenType.Array)
            {
                var list = new List<double>();
                foreach (JToken x in t)
                {
                    if (x.Type != JTokenType.Integer && x.Type != JTokenType.Float)
                        throw new JsonSerializationException("expected a number in the list, got " + x.Type);
                    list.Add(x.Value<double>());
                }
                return new NumberList(list) { WasArray = true };
            }
            throw new JsonSerializationException("expected a number or an array of numbers, got " + t.Type);
        }

        public override void WriteJson(JsonWriter writer, NumberList value, JsonSerializer serializer)
        {
            if (!value.WasArray && value.Count == 1) { writer.WriteValue(value.First); return; }
            writer.WriteStartArray();
            foreach (double v in value.Values) writer.WriteValue(v);
            writer.WriteEndArray();
        }
    }

    internal sealed class NumberOrTextConverter : JsonConverter<NumberOrText>
    {
        public override NumberOrText ReadJson(JsonReader reader, Type objectType, NumberOrText existingValue, bool hasExistingValue, JsonSerializer serializer)
        {
            switch (reader.TokenType)
            {
                case JsonToken.Null: return null;
                case JsonToken.Integer:
                case JsonToken.Float: return new NumberOrText { Number = Convert.ToDouble(reader.Value, System.Globalization.CultureInfo.InvariantCulture) };
                case JsonToken.String: return new NumberOrText { Text = (string)reader.Value };
                default: throw new JsonSerializationException("expected a number or a string, got " + reader.TokenType);
            }
        }

        public override void WriteJson(JsonWriter writer, NumberOrText value, JsonSerializer serializer)
        {
            if (value.Number.HasValue) writer.WriteValue(value.Number.Value); else writer.WriteValue(value.Text);
        }
    }

    internal sealed class ObjectOrTextConverter : JsonConverter
    {
        public override bool CanConvert(Type objectType) =>
            objectType.IsGenericType && objectType.GetGenericTypeDefinition() == typeof(ObjectOrText<>);

        public override object ReadJson(JsonReader reader, Type objectType, object existingValue, JsonSerializer serializer)
        {
            if (reader.TokenType == JsonToken.Null) return null;
            object result = Activator.CreateInstance(objectType);
            if (reader.TokenType == JsonToken.String)
            {
                objectType.GetProperty("Text").SetValue(result, (string)reader.Value);
                return result;
            }
            if (reader.TokenType != JsonToken.StartObject)
                throw new JsonSerializationException("expected an object or a string, got " + reader.TokenType);
            Type inner = objectType.GetGenericArguments()[0];
            objectType.GetProperty("Value").SetValue(result, serializer.Deserialize(reader, inner));
            return result;
        }

        public override void WriteJson(JsonWriter writer, object value, JsonSerializer serializer)
        {
            Type t = value.GetType();
            object v = t.GetProperty("Value").GetValue(value);
            if (v != null) serializer.Serialize(writer, v);
            else writer.WriteValue((string)t.GetProperty("Text").GetValue(value));
        }
    }

    internal static class JsonPairs
    {
        public static double[] ReadPair(JsonReader reader, string what)
        {
            JToken t = JToken.Load(reader);
            if (t.Type != JTokenType.Array || ((JArray)t).Count != 2)
                throw new JsonSerializationException("expected " + what + " as a 2-element array, got " + t.ToString(Formatting.None));
            var r = new double[2];
            for (int i = 0; i < 2; i++)
            {
                JToken x = t[i];
                if (x.Type != JTokenType.Integer && x.Type != JTokenType.Float)
                    throw new JsonSerializationException("expected numbers in " + what + ", got " + t.ToString(Formatting.None));
                r[i] = x.Value<double>();
            }
            return r;
        }
    }
}
