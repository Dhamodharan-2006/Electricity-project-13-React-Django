from typing import Any
from django.db.models.query import QuerySet
from django.shortcuts import render, HttpResponse
import pandas as pd
from .models import Applicant, Connection, Status
from datetime import datetime
from django.views.generic import ListView
from django.http import JsonResponse
from django.core.paginator import Paginator
import json
from django.utils.dateparse import parse_date
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Count
from django.db.models.functions import TruncMonth

def index(request):
    return render(request, "index.html")

def login(request):
    return render(request, "login.html")

def uploaddata(request):
    try:
        filepath = "electricity_board_case_study.csv"
        df = pd.read_csv(filepath, encoding="latin-1")

        for _, row in df.iterrows():

            applicant, _ = Applicant.objects.get_or_create(
                Applicant_Name=applicant,
                Gender=row['Gender'],
                District=row['District'],
                State=row['State'],
                pincode=row['pincode'],
                ownership=row['Ownership'],
                GovtID_Type=row['Govt_ID_Type'],
                ID_Number=row['Govt_ID_Number'],
                Category=row['Category']
            )

            status, _ = Status.objects.get_or_create(
                Status_Name=row['Status']
            )

            
            Date_of_Application = datetime.strptime(
                row['Date_of_Application'], "%Y-%m-%d"
            ).date()

            
            Date_of_Modified = datetime.strptime(
                row['Date_of_Modified'], "%Y-%m-%d"
            ).date()

            Connection.objects.get_or_create(
                Applicant=Applicant,
                Load_Applied=row['Load_Applied'],
                Date_of_Application=Date_of_Application,
                Date_of_Modified=Date_of_Modified,
                Status=status,
                Reviewer_ID=row['Reviewer_ID'],
                Reviewer_Name=row['Reviewer_Name'],
                Reviewer_Comments=row['Reviewer_Comments'],
            )

        return HttpResponse("File data uploaded or updated successfully")

    except Exception as e:
        return HttpResponse(f"Error while uploading data: {e}")
class ConnectionListView(ListView):
    model = Connection
    context_object_name = 'connection'
    paginate_by = 50

    def get_queryset(self):
        queryset=super().get_queryset()
        search_query=self.request.GET.get('search')

        start_date_param=self.request.GET.get('start_date')
        end_date_param=self.request.GET.get('end_date')

        start_date=parse_date(start_date_param) if start_date_param else None
        end_date=parse_date(end_date_param) if end_date_param else None

        

        if search_query:
            queryset=queryset.filter(id=search_query)

        if start_date and end_date:
            queryset=queryset.filter(Date_of_Application__gte=start_date,Date_of_Application__lte=end_date)

        return queryset
    
    def get_context_data(self, **kwargs):
        context=super().get_context_data(**kwargs)
        context['search_query']=self.request.GET.get('search')
        return context
        
    def render_to_response(self, context, **response_kwargs):
        page_obj = context['page_obj']
        serialized_data=[
            {
                'id':conn.id,
                
                'Status':conn.Status.Status_Name,
                'Applicant':{
                    'Applicant':conn.Applicant.Applicant_Name,
                    'Gender':conn.Applicant.Gender,
                    'District':conn.Applicant.District,
                    'State':conn.Applicant.State,
                    'pincode':conn.Applicant.pincode,
                    'Load_Applied':conn.Load_Applied,
                    'ownership':conn.Applicant.ownership,
                    'Date_of_Application':conn.Date_of_Application,
                    'Date_of_Modified':conn.Date_of_Modified,
                    'GovtID_Type':conn.Applicant.GovtID_Type,
                    'ID_Number':conn.Applicant.ID_Number,
                    'Category':conn.Applicant.Category,
                },
                'Reviewer_ID':conn.Reviewer_ID,
                'Reviewer_Name':conn.Reviewer_Name,
                'Reviewer_Comments':conn.Reviewer_Comments,
            }
            for conn in page_obj
        ]


     
        response_data = {
        'data': serialized_data,
        'total_pages': page_obj.paginator.num_pages,
        'current_page': page_obj.number,
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
        'total_records': page_obj.paginator.count
    }

        return JsonResponse(response_data)
    
@csrf_exempt
def update_applicant(request,id):
    if request.method=='GET':
        try:
            applicant=Applicant.objects.get(pk=id)
            connection=Connection.objects.get(Applicant=applicant)
            applicant_data={
                'Applicant_Name':applicant.Applicant_Name,
                'Gender':applicant.Gender,
                'District':applicant.District,
                'State':applicant.State,
                'Pincode':applicant.pincode,
                'Ownership':applicant.ownership,
                'GovtID_Type':applicant.GovtID_Type,
                'ID_Number':applicant.ID_Number,
                'Category':applicant.Category
            }
            connection_data={
                'Load_Applied':connection.Load_Applied,
                "Date_of_Application":connection.Date_of_Application,
                'Date_of_Modified':connection.Date_of_Modified,
                'Status': connection.Status.Status_Name,
                'Reviewer_ID':connection.Reviewer_ID,
                'Reviewer_Name':connection.Reviewer_Name,
                'Reviewer_Comments':connection.Reviewer_Comments
            }
            return JsonResponse({'applicant':applicant_data,'connection':connection_data})
        except Applicant.DoesNotExist:
            return JsonResponse({'error':"Applicant not Found"},status=404)
        except Connection.DoesNotExist:
            return JsonResponse({'error':"Connection not Found"},status=404)
    elif request.method=='POST':
        try:
            applicant=Applicant.objects.get(pk=id)
            connection=Connection.objects.get(Applicant=applicant)
            data=json.loads(request.body)
            status_name=data.get('connection',{}).get('Status')
            status_instance=Status.objects.filter(Status_Name=status_name).first()
            if status_instance:
                applicant_data=data.get('applicant',{})
                for key,value in applicant_data.items():
                    setattr(applicant,key,value)
                    applicant.save()
                connection_data=data.get('connection',{})
                for key,value in connection_data.items():
                    if key!='Status':
                        setattr(connection,key,value)
                connection.Status=status_instance
                connection.save()
                return JsonResponse({'success':'Applicant details updated sucessfully'})
            else:
                return JsonResponse({'error':'Invalid status value'},status=400)
        except Applicant.DoesNotExist:
            return JsonResponse({'error':'Applicant not found'},status=404)
        except Connection.DoesNotExist:
            return JsonResponse({'error':'Connection not found'},status=404)

def connectionvisualization(request):
    connection_requests=Connection.objects.all().values('Date_of_Application__year','Date_of_Application__month').annotate(total_requests=Count('id'))
    labels=[f"{x['Date_of_Application__year']}-{x['Date_of_Application__month']}" for x in connection_requests]
    total_requests=[x['total_requests'] for x in connection_requests]

    context={
        'labels':labels,
        'total_requests':total_requests,
    }
    return render(request,'connectionvisualization.html',context)

def connectionrequestdata(request):
    selected_status = request.GET.get('status', '').strip()

    qs = Connection.objects.exclude(Date_of_Application__isnull=True)

    if selected_status:
        qs = qs.filter(Status__Status_Name__iexact=selected_status)

    data = (
        qs.annotate(month=TruncMonth('Date_of_Application'))
          .values('month')
          .annotate(total_requests=Count('id'))
          .order_by('month')
    )

    return JsonResponse({
        'labels': [d['month'].strftime('%B %Y') for d in data],
        'total_requests': [d['total_requests'] for d in data]
    })
