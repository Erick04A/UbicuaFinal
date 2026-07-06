using System;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using UnityEngine;

public class UDPARReceiver : MonoBehaviour
{
    private UdpClient udpClient;
    private Thread receiveThread;
    public int port = 5005;
    public TextMesh textoAR;
    private string lastMessage = "";

    void Start()
    {
        try
        {
            udpClient = new UdpClient(port);
            receiveThread = new Thread(new ThreadStart(ReceiveData));
            receiveThread.IsBackground = true;
            receiveThread.Start();
            Debug.Log("Receptor UDP iniciado en el puerto " + port);
        }
        catch (Exception ex)
        {
            Debug.LogError("Error al iniciar receptor UDP: " + ex.Message);
        }
    }

    void ReceiveData()
    {
        IPEndPoint anyIP = new IPEndPoint(IPAddress.Any, 0);
        while (true)
        {
            try
            {
                byte[] data = udpClient.Receive(ref anyIP);
                string text = Encoding.UTF8.GetString(data);
                lastMessage = text;
            }
            catch (ThreadAbortException)
            {
                break;
            }
            catch (Exception ex)
            {
                Debug.LogError("Error en recepción UDP: " + ex.Message);
            }
        }
    }

    void Update()
    {
        if (!string.IsNullOrEmpty(lastMessage))
        {
            if (lastMessage.StartsWith("DATA,"))
            {
                string[] partes = lastMessage.Substring(5).Split(',');
                float temp = float.Parse(partes[0]);
                float hum = float.Parse(partes[1]);
                textoAR.text = "Temp: " + temp.ToString("0.0") + " C\nHumedad: " + hum.ToString("0") + " %";
            }
        }
    }

    void OnApplicationQuit()
    {
        if (receiveThread != null && receiveThread.IsAlive)
        {
            receiveThread.Abort();
        }
        if (udpClient != null)
        {
            udpClient.Close();
        }
    }
}
